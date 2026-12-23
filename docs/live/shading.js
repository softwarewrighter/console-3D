// Shading preview: each model's GLB under four shadings, to judge the baked
// ambient occlusion (glTF occlusionTexture on TEXCOORD_1) against a flat view.
// Mouse and touch only: the shared viewer controls own the keyboard.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const params = new URLSearchParams(location.search);
const $ = s => document.querySelector(s);
const stage = $('#stage'), status = $('#status');

const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
stage.append(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#222c31');
const environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture;
const camera = new THREE.PerspectiveCamera(35, 1, .005, 20);
const orbit = new OrbitControls(camera, renderer.domElement);

// One key light from the front left, high, casting a soft shadow onto a
// floor that only receives it. Both are sized to each model when it loads.
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
key.shadow.radius = 6;
scene.add(key, key.target);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({opacity: .35}));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
scene.add(floor);

let queued = false, lastMs = 0;
function draw() {
  if (queued) return;
  queued = true;
  requestAnimationFrame(() => {
    queued = false;
    const t = performance.now();
    renderer.render(scene, camera);
    lastMs = performance.now() - t;
    stats();
  });
}
orbit.addEventListener('change', draw);

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  if (!w || !h) return;
  camera.aspect = w / h; camera.updateProjectionMatrix();
  renderer.setSize(w, h, false); draw();
}
new ResizeObserver(resize).observe(stage);

// Each mesh keeps its own materials (lit) and an unlit copy (flat), the copy
// built as simple viewers build theirs, carrying the baked AO map across.
let meshes = [], root = null, box = null, current = null, glbBytes = 0, aoImage = '';
function unlit(m) {
  return new THREE.MeshBasicMaterial({color: m.color, map: m.map, aoMap: m.aoMap, side: m.side,
    transparent: m.transparent, opacity: m.opacity, alphaTest: m.alphaTest});
}

const MODES = {
  flat: {lit: false, ao: false}, flatAO: {lit: false, ao: true},
  lit: {lit: true, ao: false}, litAO: {lit: true, ao: true},
};
let mode = MODES[params.get('mode')] ? params.get('mode') : 'litAO';
function apply() {
  const {lit, ao} = MODES[mode];
  const strength = ao ? Number($('#ao').value) : 0;
  for (const {mesh, litMaterial, flatMaterial} of meshes) {
    mesh.material = lit ? litMaterial : flatMaterial;
    mesh.material.aoMapIntensity = strength;
  }
  scene.environment = lit ? environment : null;
  scene.environmentIntensity = .9;
  key.visible = floor.visible = lit;
  renderer.toneMappingExposure = Number($('#exposure').value);
  renderer.toneMapping = lit ? THREE.ACESFilmicToneMapping : THREE.NoToneMapping;
  document.querySelectorAll('[data-mode]').forEach(b => b.classList.toggle('active', b.dataset.mode === mode));
  setParams();
  draw();
}

// Cameras from the model's bounds, in glTF Y-up; every model faces +Z.
const VIEWS = {
  overview: {dir: [.55, .42, .82], distance: 1.7},
  front: {dir: [0, .12, 1], distance: 1.75},
  side: {dir: [1, .12, .05], distance: 1.75},
  top: {dir: [0, 1, .03], distance: 1.75},
  close: {dir: [.4, .55, .8], distance: .75},
};
function look(name) {
  if (!box) return;
  const {dir, distance} = VIEWS[name];
  const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  const extent = Math.max(size.x, size.y, size.z);
  orbit.target.copy(center);
  camera.position.copy(center).addScaledVector(new THREE.Vector3(...dir).normalize(), extent * distance);
  orbit.update(); draw();
}

function frame() {
  box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  const extent = Math.max(size.x, size.y, size.z);
  camera.near = extent / 400; camera.far = extent * 30; camera.updateProjectionMatrix();
  orbit.minDistance = extent * .05; orbit.maxDistance = extent * 6;
  key.target.position.copy(center);
  key.position.copy(center).add(new THREE.Vector3(-.6, 1.1, .9).multiplyScalar(extent * 1.5));
  Object.assign(key.shadow.camera, {left: -extent, right: extent, top: extent, bottom: -extent, near: extent * .1, far: extent * 6});
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.bias = -.0004; key.shadow.normalBias = extent * .004;
  floor.scale.setScalar(extent * 6);
  floor.position.set(center.x, box.min.y, center.z);
}

function stats() {
  if (!current) return;
  const info = renderer.info.render;
  $('#stats').innerHTML = `${current.name} · <a href="${current.glb}" download>${(glbBytes / 1024).toFixed(0)} KiB GLB</a> · <a href="${current.report}">build report</a> · ${info.triangles} triangles · ${info.calls} draw calls · AO ${aoImage || 'none'} · last frame ${lastMs.toFixed(1)} ms CPU`;
}

function dispose(object) {
  object.traverse(o => {
    if (!o.isMesh) return;
    o.geometry.dispose();
  });
  for (const {litMaterial, flatMaterial} of meshes) {
    for (const m of [litMaterial, flatMaterial]) {
      for (const t of [m.map, m.aoMap, m.normalMap, m.emissiveMap, m.roughnessMap, m.metalnessMap]) t?.dispose();
      m.dispose();
    }
  }
}

let generation = 0;
async function load(model) {
  const token = ++generation;
  current = model;
  status.textContent = `Loading ${model.name}…`;
  document.querySelectorAll('#models button').forEach(b => b.classList.toggle('active', b.dataset.model === model.id));
  setParams();
  const response = await fetch(model.glb, {cache: 'no-store'});
  if (!response.ok) throw new Error(`${model.glb}: ${response.status}`);
  const data = await response.arrayBuffer();
  const gltf = await new GLTFLoader().parseAsync(data, '');
  if (token !== generation) return;
  if (root) { scene.remove(root); dispose(root); }
  meshes = []; aoImage = ''; glbBytes = data.byteLength; root = gltf.scene;
  root.traverse(o => {
    if (o.userData.hidden) o.visible = false;  // optional parts shipped hidden, such as loaded paper
    if (!o.isMesh) return;
    o.castShadow = true;
    const m = o.material;
    if (m.aoMap) aoImage = `${m.aoMap.image.width}² on UV ${m.aoMap.channel}`;
    meshes.push({mesh: o, litMaterial: m, flatMaterial: unlit(m)});
  });
  scene.add(root);
  frame();
  status.textContent = aoImage ? '' : 'This GLB has no baked occlusion.';
  $('#title').textContent = model.name;
  document.title = `${model.name} · Console 3D · baked AO and lighting`;
  apply(); look('overview');
}

function setParams() {
  const query = new URLSearchParams({model: current?.id ?? '', mode});
  history.replaceState(null, '', `?${query}`);
}

document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => { mode = b.dataset.mode; apply(); });
document.querySelectorAll('[data-camera]').forEach(b => b.onclick = () => look(b.dataset.camera));
for (const id of ['ao', 'exposure']) {
  $('#' + id).oninput = () => { $(`#${id}-value`).textContent = Number($('#' + id).value).toFixed(2); apply(); };
}

const fail = e => { status.textContent = 'Could not load the model: ' + e.message; console.error(e); };
fetch('models.json', {cache: 'no-store'}).then(r => r.json()).then(models => {
  for (const model of models) {
    const b = document.createElement('button');
    b.type = 'button'; b.dataset.model = model.id; b.textContent = model.name;
    b.onclick = () => load(model).catch(fail);
    $('#models').append(b);
  }
  const first = models.find(m => m.id === params.get('model')) ?? models.find(m => m.id === '2741') ?? models[0];
  return load(first);
}).catch(fail);
