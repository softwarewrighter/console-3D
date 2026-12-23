// The interactive models beside the photo: our GLBs in three.js (the latest
// and the prior revision, each on its own canvas), opening at the camera
// matched to the photo. Drag to orbit, right-drag or two fingers to pan, wheel
// or pinch to zoom. Each view moves on its own (the user asked for independent
// views, 2026-12-22); reset() returns both to the matched view. Mouse and
// touch only: no keyboard listener. Called from the Yew app (src/main.rs).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const viewers = new Map(); // canvas -> viewer
const models = new Map(); // viewer id + url -> Promise<THREE.Object3D>, so a model's photos share one load
let nextId = 0;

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
  controls.rotateSpeed = .5; // the panes are small: finer turns per pixel
  const v = {id: nextId++, canvas, renderer, scene, key, floor, camera, controls, root: null, view: null, size: [1, 1], token: 0, queued: false};
  v.draw = () => {
    if (v.queued) return;
    v.queued = true;
    requestAnimationFrame(() => { v.queued = false; renderer.render(scene, camera); });
  };
  controls.addEventListener('change', () => v.draw());
  controls.addEventListener('start', () => pivot(v));
  new ResizeObserver(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w && h) { renderer.setSize(w, h, false); v.draw(); }
  }).observe(canvas);
  return v;
}

function load(v, url) {
  const key = `${v.id} ${url}`;
  if (!models.has(key)) {
    models.set(key, new GLTFLoader().loadAsync(url).then(gltf => {
      gltf.scene.traverse(o => { if (o.isMesh) o.castShadow = true; });
      // Optional parts shipped hidden (glTF extras {"hidden": true}), such as loaded paper.
      gltf.scene.traverse(o => { if (o.userData.hidden) o.userData.optional = true; });
      return gltf.scene;
    }));
  }
  return models.get(key);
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
  v.pivoted = false;
  v.controls.update();
  v.draw();
}

// A camera fitted to a photo can aim far from the model and lean on a large
// shift (a crop of a telephoto shot); orbiting about that aim point throws the
// model out of view. So when the user starts to drag, the pivot moves to the
// model's centre: the camera turns to face it, the view offset keeps it on
// the same pixel, and the field of view is set so the model keeps its size on
// screen (measured from its bounding box, before and after the turn).
// The bounds of what is shown: the parts this photo hides do not count.
function shownBox(root) {
  const box = new THREE.Box3();
  root.updateMatrixWorld();
  root.traverse(o => {
    if (!o.isMesh) return;
    for (let p = o; p; p = p.parent) if (!p.visible) return;
    o.geometry.computeBoundingBox();
    box.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld));
  });
  return box;
}

function pivot(v) {
  if (v.pivoted || !v.root) return;
  v.pivoted = true;
  const c = v.camera, [w, h] = v.size;
  c.updateMatrixWorld();
  const box = shownBox(v.root);
  const centre = box.getCenter(new THREE.Vector3());
  const seen = centre.clone().project(c);
  // On-screen size near the pivot: how far apart short steps along the three
  // axes land, so the turn keeps the model's size where the eye is looking.
  const step = box.getSize(new THREE.Vector3()).length() * .05;
  const local = () => {
    c.updateMatrixWorld();
    const o = centre.clone().project(c);
    let sum = 0;
    for (const axis of [[1, 0, 0], [0, 1, 0], [0, 0, 1]]) {
      const q = centre.clone().add(new THREE.Vector3(...axis).multiplyScalar(step)).project(c);
      sum += Math.hypot((q.x - o.x) * w, (q.y - o.y) * h);
    }
    return sum;
  };
  const before = local();
  c.lookAt(centre);
  c.clearViewOffset();
  c.updateProjectionMatrix();
  for (let i = 0; i < 4; i++) {  // the size goes as 1/tan(fov/2)
    c.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(c.fov) / 2) * local() / before));
    c.updateProjectionMatrix();
  }
  c.setViewOffset(w, h, -seen.x * w / 2, seen.y * h / 2, w, h);
  c.updateProjectionMatrix();
  v.controls.target.copy(centre);
  v.controls.maxDistance = Math.max(v.controls.maxDistance, c.position.distanceTo(centre) * 2);
  v.controls.update();
}

// Show `url` from `view` (JSON) on `canvas`, for a photo `width` x `height`.
// Calls `ready(error)` once the model is shown (error empty) or failed.
export function show(canvas, url, viewJson, width, height, ready) {
  if (!viewers.has(canvas)) viewers.set(canvas, make(canvas));
  const v = viewers.get(canvas), token = ++v.token;
  v.view = JSON.parse(viewJson);
  v.size = [width, height];
  load(v, url).then(root => {
    if (token !== v.token) return;
    if (v.root !== root) {
      if (v.root) v.scene.remove(v.root);
      v.root = root;
      v.scene.add(root);
      stage(v);
    }
    // Parts the photo does not show (glTF node names, as the loader sanitizes them).
    const hide = new Set((v.view.hide ?? []).map(n => THREE.PropertyBinding.sanitizeNodeName(n)));
    root.traverse(o => { if (hide.has(o.name) || o.userData.optional) o.visible = false; else if (o.name) o.visible = true; });
    match(v);
    ready('');
  }, error => { if (token === v.token) ready(String(error?.message ?? error)); });
}

export function reset() {
  for (const [canvas, v] of viewers) {
    if (!canvas.isConnected) viewers.delete(canvas);
    else if (v.view) match(v);
  }
}
