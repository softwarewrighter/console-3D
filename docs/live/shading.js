// Shading preview: one GLB under four shadings, to judge the baked ambient
// occlusion (glTF occlusionTexture on TEXCOORD_1) against today's flat view.
// Mouse and touch only: the shared viewer controls own the keyboard.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const params = new URLSearchParams(location.search);
const MODEL = params.get('model') || '2741/ibm2741.glb';
const $ = s => document.querySelector(s);
const stage = $('#stage'), status = $('#status');

const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
stage.append(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#222c31');
const pmrem = new THREE.PMREMGenerator(renderer);
const environment = pmrem.fromScene(new RoomEnvironment(), .04).texture;
const camera = new THREE.PerspectiveCamera(35, 1, .005, 20);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.minDistance = .08; orbit.maxDistance = 3;

// One key light from the front left, high, casting a soft shadow onto a
// floor that only receives it.
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.position.set(-.6, 1.1, .9);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, {left: -.45, right: .45, top: .45, bottom: -.45, near: .1, far: 3});
key.shadow.radius = 6; key.shadow.bias = -.0004; key.shadow.normalBias = .002;
scene.add(key);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(3, 3), new THREE.ShadowMaterial({opacity: .35}));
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

// Each mesh keeps its own materials (lit) and an unlit copy (flat), the
// copy built as the Selectric viewers build theirs, plus the baked AO map.
const meshes = [];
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
  draw();
}

// Cameras in glTF Y-up meters; the front of the 2741 faces +Z.
const CAMERAS = {
  overview: {target: [0, .09, 0], from: [.5, .38, .75]},
  keyboard: {target: [0, .04, .12], from: [.12, .26, .3]},
  mechanism: {target: [-.06, .1, -.07], from: [.14, .14, .2]},
  side: {target: [0, .08, 0], from: [.85, .16, .05]},
};
function look(name) {
  const {target, from} = CAMERAS[name];
  orbit.target.set(...target);
  camera.position.set(target[0] + from[0], target[1] + from[1], target[2] + from[2]);
  orbit.update(); draw();
}

let glbBytes = 0, aoImage = '';
function stats() {
  const info = renderer.info.render;
  $('#stats').textContent = `${MODEL} · ${(glbBytes / 1024).toFixed(0)} KiB · ${info.triangles} triangles · ${info.calls} draw calls · AO ${aoImage || 'none'} · last frame ${lastMs.toFixed(1)} ms CPU`;
}

async function load() {
  const response = await fetch(MODEL, {cache: 'no-store'});
  if (!response.ok) throw new Error(`${MODEL}: ${response.status}`);
  const data = await response.arrayBuffer();
  glbBytes = data.byteLength;
  const gltf = await new GLTFLoader().parseAsync(data, '');
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = true;
    const m = o.material;
    if (m.aoMap) aoImage = `${m.aoMap.image.width}² on UV ${m.aoMap.channel}`;
    meshes.push({mesh: o, litMaterial: m, flatMaterial: unlit(m)});
  });
  scene.add(gltf.scene);
  status.textContent = aoImage ? '' : 'This GLB has no baked occlusion.';
  apply(); look('overview');
}

document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => { mode = b.dataset.mode; apply(); });
document.querySelectorAll('[data-camera]').forEach(b => b.onclick = () => look(b.dataset.camera));
for (const id of ['ao', 'exposure']) {
  $('#' + id).oninput = () => { $(`#${id}-value`).textContent = Number($('#' + id).value).toFixed(2); apply(); };
}
load().catch(e => { status.textContent = 'Could not load the model: ' + e.message; console.error(e); });
