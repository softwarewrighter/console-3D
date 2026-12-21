// The interactive model beside the photo: our GLB in three.js, opening at the
// camera matched to the photo. Drag to orbit, right-drag or two fingers to
// pan, wheel or pinch to zoom; reset() returns to the matched view. Mouse and
// touch only: no keyboard listener. Called from the Yew app (src/main.rs).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

let viewer = null;
const models = new Map(); // url -> Promise<THREE.Object3D>, so a model's photos share one load

function make(canvas) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = .9;
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.radius = 6;
  scene.add(key, key.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({opacity: .3}));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);
  const camera = new THREE.PerspectiveCamera(35, 1, .01, 100);
  const controls = new OrbitControls(camera, canvas);
  const v = {canvas, renderer, scene, key, floor, camera, controls, root: null, view: null, size: [1, 1], token: 0, queued: false};
  v.draw = () => {
    if (v.queued) return;
    v.queued = true;
    requestAnimationFrame(() => { v.queued = false; renderer.render(scene, camera); });
  };
  controls.addEventListener('change', v.draw);
  new ResizeObserver(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w && h) { renderer.setSize(w, h, false); v.draw(); }
  }).observe(canvas);
  return v;
}

function load(url) {
  if (!models.has(url)) {
    models.set(url, new GLTFLoader().loadAsync(url).then(gltf => {
      gltf.scene.traverse(o => { if (o.isMesh) o.castShadow = true; });
      return gltf.scene;
    }));
  }
  return models.get(url);
}

// Size the light, shadow and floor to the model.
function stage(v) {
  const box = new THREE.Box3().setFromObject(v.root);
  const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  const extent = Math.max(size.x, size.y, size.z);
  v.key.target.position.copy(center);
  v.key.position.copy(center).add(new THREE.Vector3(-.6, 1.1, .9).multiplyScalar(extent * 1.5));
  Object.assign(v.key.shadow.camera, {left: -extent, right: extent, top: extent, bottom: -extent, near: extent * .1, far: extent * 6});
  v.key.shadow.camera.updateProjectionMatrix();
  v.key.shadow.bias = -.0004;
  v.key.shadow.normalBias = extent * .004;
  v.floor.scale.setScalar(extent * 6);
  v.floor.position.set(center.x, box.min.y, center.z);
  v.camera.near = extent / 400;
  v.camera.far = extent * 40;
  v.controls.minDistance = extent * .05;
  v.controls.maxDistance = extent * 8;
}

// The matched camera: position, orbit target, up, vertical field of view and
// Blender's lens shift (a fraction of the frame's longer side), reproduced as
// a view offset so the model sits where it sits in the photo.
function match(v) {
  const {position, target, up, fov, shift} = v.view;
  const [w, h] = v.size, longest = Math.max(w, h);
  const c = v.camera;
  c.fov = fov;
  c.aspect = w / h;
  c.up.set(...up);
  c.position.set(...position);
  v.controls.target.set(...target);
  c.lookAt(...target);
  c.setViewOffset(w, h, shift[0] * longest, -shift[1] * longest, w, h);
  c.updateProjectionMatrix();
  v.controls.update();
  v.draw();
}

// Show `url` from `view` (JSON) on `canvas`, for a photo `width` x `height`.
// Calls `ready(error)` once the model is shown (error empty) or failed.
export function show(canvas, url, viewJson, width, height, ready) {
  if (!viewer || viewer.canvas !== canvas) viewer = make(canvas);
  const v = viewer, token = ++v.token;
  v.view = JSON.parse(viewJson);
  v.size = [width, height];
  load(url).then(root => {
    if (token !== v.token) return;
    if (v.root !== root) {
      if (v.root) v.scene.remove(v.root);
      v.root = root;
      v.scene.add(root);
      stage(v);
    }
    // Parts the photo does not show (glTF node names, as the loader sanitizes them).
    const hide = new Set((v.view.hide ?? []).map(n => THREE.PropertyBinding.sanitizeNodeName(n)));
    root.traverse(o => { if (hide.has(o.name)) o.visible = false; else if (o.name) o.visible = true; });
    match(v);
    ready('');
  }, error => { if (token === v.token) ready(String(error?.message ?? error)); });
}

export function reset() {
  if (viewer?.view) match(viewer);
}
