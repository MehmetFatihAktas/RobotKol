import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const degToRad = (deg) => (deg * Math.PI) / 180;

// Geometry from 13_mekanik_olcu_FINAL.md (2026-06-04).
// Zero pose: camera lens at (150, 140, 780) facing +Z.
// Joint axes (local frame): J1 +Z, J2 -X, J3 +X, J4 -X, S1 +Z, S2 +Y.
const geometry = {
  platform: { width: 500, depth: 500 },
  p1: V(80, 80, 100),
  j1ToJ2: V(-40, 0, 60),
  j2ToJ3: V(40, 0, 180),
  j3ToJ4: V(-40, 0, 180),
  j4ToServo1: V(30, -20, 140),
  servo1ToServo2: V(15, 0, 60),
  servo2ToTrayCenter: V(-15, 80, 60),
  trayCenterToCameraLens: V(80, 0, 0),
  tray: {
    width: 190,
    length: 100,
    rimHeight: 20,
    floorThickness: 8,
    rimThickness: 12,
    // centerX / rearY are mesh-drawing offsets relative to the
    // trayCenter computed in computePose(). New convention:
    //   trayCenter is exactly at the geometric middle of the tray basin,
    //   so the mesh "anchor" is at (0, -length/2, 0) in tray local frame.
    centerX: 0,
    rearY: -50,
  },
};

const colors = {
  wall: 0xe7e7e4,
  platform: 0xf3f4ef,
  grid: 0xb7bbb2,
  baseGrey: 0x6b7072,
  baseDark: 0x151719,
  motor: 0x17191c,
  motorCap: 0x8b8f91,
  servoBody: 0x162032,
  servoCase: 0x101318,
  servoLabel: 0x2c6a91,
  servoHorn: 0xc7c9c4,
  bracket: 0x2b2d31,
  bracketGrey: 0x8d9494,
  armWhite: 0xe8e8e2,
  armGrey: 0x9aa0a2,
  jointGold: 0xd6a642,
  trayGreen: 0x45bf78,
  trayInner: 0x69d28f,
  wood: 0x9c7757,
  bolt: 0xd8d8d0,
  cableRed: 0xc74f46,
  cableOrange: 0xe28b43,
  cableDark: 0x222426,
  x: 0xd34235,
  y: 0x2b8c4b,
  z: 0x2e67d1,
  axis: 0x111111,
};

const state = {
  j1: 0,
  j2: 0,
  j3: 0,
  j4: 0,
  s1: 0,
  s2: 0,
  showAxes: true,
  showMeasurements: true,
};

const canvas = document.querySelector("#sim-canvas");
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf1f2ef);

const camera = new THREE.PerspectiveCamera(52, 1, 1, 5000);
camera.position.set(760, -980, 890);
camera.up.set(0, 0, 1);
camera.lookAt(120, 170, 430);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(120, 170, 430);
controls.enableDamping = true;
controls.dampingFactor = 0.08;

scene.add(new THREE.HemisphereLight(0xffffff, 0x747a74, 1.45));
const keyLight = new THREE.DirectionalLight(0xffffff, 2.35);
keyLight.position.set(330, -420, 900);
keyLight.castShadow = true;
keyLight.shadow.camera.near = 50;
keyLight.shadow.camera.far = 1700;
keyLight.shadow.camera.left = -700;
keyLight.shadow.camera.right = 700;
keyLight.shadow.camera.top = 760;
keyLight.shadow.camera.bottom = -760;
scene.add(keyLight);

const dynamic = new THREE.Group();
const labels = new THREE.Group();
scene.add(dynamic, labels);

const parts = {
  joints: [],
  links: [],
  motors: [],
  servos: [],
  brackets: [],
  trayGroup: null,
  axisHelpers: [],
  cableLines: [],
  cameraArrow: null,
  pathLine: null,
  measurementGroup: null,
  hubGroup: null,
};

initStaticScene();
initDynamicScene();
bindControls();
updateRobot();
resize();
animate();

function initStaticScene() {
  const table = new THREE.Mesh(
    new THREE.BoxGeometry(geometry.platform.width, geometry.platform.depth, 18),
    mat(colors.platform, 0.72)
  );
  table.position.set(250, 250, -9);
  table.receiveShadow = true;
  scene.add(table);

  scene.add(makeGrid(500, 50));
  addSimpleWall();
  addBaseAssembly();
  addWorldAxes();
  addUserArrow();

  labels.add(makeTextSprite("J1", V(122, 60, 124)));
  labels.add(makeTextSprite("J2", V(122, 62, 170)));
  labels.add(makeTextSprite("J3", V(112, 153, 350)));
  labels.add(makeTextSprite("J4", V(112, 62, 528)));
  labels.add(makeTextSprite("yesil telefon tepsisi", V(180, 260, 690)));
}

function initDynamicScene() {
  for (let i = 0; i < 7; i += 1) {
    const radius = i < 4 ? 15 : i < 6 ? 11 : 8;
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 28, 18), mat(i < 4 ? colors.jointGold : colors.bracket, 0.42));
    mesh.castShadow = true;
    dynamic.add(mesh);
    parts.joints.push(mesh);
  }

  const linkSpecs = [
    { w: 26, d: 22, color: colors.armGrey },
    { w: 32, d: 24, color: colors.armWhite },
    { w: 32, d: 24, color: colors.armWhite },
    { w: 22, d: 20, color: colors.bracketGrey },
    { w: 8, d: 8, color: colors.servoHorn },
    { w: 14, d: 12, color: colors.wood },
  ];
  for (const spec of linkSpecs) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), mat(spec.color, 0.55));
    mesh.castShadow = true;
    dynamic.add(mesh);
    parts.links.push({ mesh, ...spec });
  }

  for (let i = 0; i < 4; i += 1) {
    const motor = makeMotorGroup();
    dynamic.add(motor);
    parts.motors.push(motor);
  }

  const servo1 = makeMG996RServo("z");
  servo1.scale.set(0.72, 0.72, 0.6);
  const servo2 = makeMG996RServo("y");
  for (const servo of [servo1, servo2]) {
    dynamic.add(servo);
    parts.servos.push(servo);
  }

  for (let i = 0; i < 5; i += 1) {
    const bracket = makeUBracket();
    dynamic.add(bracket);
    parts.brackets.push(bracket);
  }

  parts.trayGroup = makeTrayGroup();
  dynamic.add(parts.trayGroup);

  parts.cameraArrow = new THREE.ArrowHelper(V(0, 0, 1), V(0, 0, 0), 78, 0x111111, 18, 10);
  dynamic.add(parts.cameraArrow);

  parts.pathLine = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: 0x6f7479 }));
  dynamic.add(parts.pathLine);

  parts.hubGroup = new THREE.Group();
  dynamic.add(parts.hubGroup);

  parts.measurementGroup = new THREE.Group();
  dynamic.add(parts.measurementGroup);

  for (let i = 0; i < 6; i += 1) {
    const arrow = new THREE.ArrowHelper(V(0, 1, 0), V(0, 0, 0), 58, colors.axis, 12, 7);
    dynamic.add(arrow);
    parts.axisHelpers.push(arrow);
  }

  for (const color of [colors.cableRed, colors.cableOrange, colors.cableDark]) {
    const line = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color }));
    dynamic.add(line);
    parts.cableLines.push(line);
  }
}

function bindControls() {
  for (const id of ["j1", "j2", "j3", "j4", "s1", "s2"]) {
    const input = document.getElementById(id);
    input.addEventListener("input", () => {
      state[id] = Number(input.value);
      updateRobot();
    });
  }
  document.getElementById("show-axes").addEventListener("change", (event) => {
    state.showAxes = event.target.checked;
    updateRobot();
  });
  document.getElementById("show-measurements").addEventListener("change", (event) => {
    state.showMeasurements = event.target.checked;
    updateRobot();
  });
  document.getElementById("reset").addEventListener("click", () => setAngles({ j1: 0, j2: 0, j3: 0, j4: 0, s1: 0, s2: 0 }));
  document.getElementById("left").addEventListener("click", () => setAngles({ j1: -45, j2: 0, j3: 0, j4: 0 }));
  document.getElementById("right").addEventListener("click", () => setAngles({ j1: 45, j2: 0, j3: 0, j4: 0 }));
}

function setAngles(next) {
  for (const [key, value] of Object.entries(next)) {
    state[key] = value;
    const input = document.getElementById(key);
    if (input) input.value = String(value);
  }
  updateRobot();
}

function updateRobot() {
  const pose = computePose(state);
  const attach = computeVisualAttachments(pose);
  const jointPoints = [pose.p1, pose.p2, pose.p3, pose.p4, pose.servo1, pose.servo2, pose.trayOrigin];

  for (let i = 0; i < parts.joints.length; i += 1) {
    parts.joints[i].position.copy(jointPoints[i]);
  }

  setBoxBetween(parts.links[0], V(80, 80, 0), pose.p1);
  setBoxBetween(parts.links[1], attach.linkJ2Start, attach.linkJ2End);
  setBoxBetween(parts.links[2], attach.linkJ3Start, attach.linkJ3End);
  setBoxBetween(parts.links[3], attach.linkJ4Start, attach.linkJ4End);
  hideBox(parts.links[4]);
  setBoxBetween(parts.links[5], attach.servo2Horn, pose.trayOrigin);

  placeMotor(parts.motors[0], pose.p1.clone().add(V(0, 0, -28)), pose.q1, "z");
  placeMotor(parts.motors[1], pose.p2, pose.q1, "y");
  placeMotor(parts.motors[2], pose.p3, pose.q2, "-y");
  placeMotor(parts.motors[3], pose.p4, pose.q3, "y");

  placeServo(parts.servos[0], pose.servo1, pose.q4);
  placeServo(parts.servos[1], pose.servo2, pose.qServo1);

  placeBracket(parts.brackets[0], pose.p2, pose.q1, 62);
  placeBracket(parts.brackets[1], pose.p3, pose.q2, 64);
  placeBracket(parts.brackets[2], pose.p4, pose.q3, 62);
  placeBracket(parts.brackets[3], pose.servo1, pose.q4, 50);
  placeBracket(parts.brackets[4], pose.trayOrigin, pose.qTray, 48);

  parts.trayGroup.position.copy(pose.trayOrigin);
  parts.trayGroup.quaternion.copy(pose.qTray);

  // Camera arrow shows the front-camera lens position and facing direction.
  // Lens is at trayCenter + (80, 0, 0) in tray-local frame; faces tray +Z.
  parts.cameraArrow.position.copy(pose.cameraLens);
  parts.cameraArrow.setDirection(pose.trayUp.clone().normalize());

  // Axis arrows show each joint's rotation axis in the JOINT's local frame,
  // which is the frame produced by all PREVIOUS joint rotations.
  // Convention matches kinematics.py: J1 +Z, J2 -X, J3 +X, J4 -X, S1 +Z, S2 +Y.
  updateAxis(parts.axisHelpers[0], pose.p1, V(0, 0, 1), pose.q1);
  updateAxis(parts.axisHelpers[1], pose.p2, V(-1, 0, 0), pose.q1);
  updateAxis(parts.axisHelpers[2], pose.p3, V(1, 0, 0), pose.q2);
  updateAxis(parts.axisHelpers[3], pose.p4, V(-1, 0, 0), pose.q3);
  updateAxis(parts.axisHelpers[4], pose.servo1, V(0, 0, 1), pose.q4);
  updateAxis(parts.axisHelpers[5], pose.servo2, V(0, 1, 0), pose.qServo1);
  for (const helper of parts.axisHelpers) helper.visible = state.showAxes;

  const pathPoints = [pose.p1, pose.p2, pose.p3, pose.p4, pose.servo1, pose.servo2, pose.trayOrigin, pose.trayCenter];
  parts.pathLine.geometry.setFromPoints(pathPoints);
  updateHubs(attach);
  updateCables(pose);
  writeReadouts(pose);
  updateMeasurements(pose);
}

function computePose(angles) {
  // Joint axes match kinematics.py: J1 +Z, J2 -X, J3 +X, J4 -X, S1 +Z, S2 +Y.
  const q1 = new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), degToRad(angles.j1));
  const p1 = geometry.p1.clone();
  const p2 = p1.clone().add(geometry.j1ToJ2.clone().applyQuaternion(q1));

  const q2 = q1.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(-1, 0, 0), degToRad(angles.j2)));
  const p3 = p2.clone().add(geometry.j2ToJ3.clone().applyQuaternion(q2));

  const q3 = q2.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), degToRad(angles.j3)));
  const p4 = p3.clone().add(geometry.j3ToJ4.clone().applyQuaternion(q3));

  const q4 = q3.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(-1, 0, 0), degToRad(angles.j4)));
  const servo1 = p4.clone().add(geometry.j4ToServo1.clone().applyQuaternion(q4));

  const qServo1 = q4.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), degToRad(angles.s1)));
  const servo2 = servo1.clone().add(geometry.servo1ToServo2.clone().applyQuaternion(qServo1));

  const qTray = qServo1.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), degToRad(angles.s2)));
  // Tray center is directly at the end of S2's link offset (no extra inner-tray math).
  const trayCenter = servo2.clone().add(geometry.servo2ToTrayCenter.clone().applyQuaternion(qTray));
  // Front camera lens is offset +X (in tray local) from tray center.
  const cameraLens = trayCenter.clone().add(geometry.trayCenterToCameraLens.clone().applyQuaternion(qTray));
  // Tray frame: forward = +Y (away from user along long axis), up = +Z (camera facing).
  const trayForward = V(0, 1, 0).applyQuaternion(qTray);
  const trayUp = V(0, 0, 1).applyQuaternion(qTray);

  // Keep `trayOrigin` as an alias of `trayCenter` for back-compat with older
  // visualization code paths that referenced the old "tray base origin".
  const trayOrigin = trayCenter.clone();

  return {
    p1, p2, p3, p4, servo1, servo2,
    trayOrigin, trayCenter, cameraLens,
    trayForward, trayUp,
    q1, q2, q3, q4, qServo1, qTray,
  };
}

function computeVisualAttachments(pose) {
  const shaft = 36;
  const linkStandOff = 64;
  const servoFace = 24;
  // Motor-shaft axes match the new geometry: J2 -X, J3 +X, J4 -X (alternating).
  const j2Axis = V(-1, 0, 0).applyQuaternion(pose.q1).normalize();
  const j3Axis = V(1, 0, 0).applyQuaternion(pose.q2).normalize();
  const j4Axis = V(-1, 0, 0).applyQuaternion(pose.q3).normalize();
  const servo1Axis = V(0, 0, 1).applyQuaternion(pose.q4).normalize();
  const servo2Axis = V(0, 1, 0).applyQuaternion(pose.qServo1).normalize();
  const linkJ2Dir = V(0, 0, 1).applyQuaternion(pose.q2).normalize();
  const linkJ3Dir = V(0, 0, 1).applyQuaternion(pose.q3).normalize();
  const linkJ4Dir = V(0, 0, 1).applyQuaternion(pose.q4).normalize();
  const linkJ2Start = pose.p2.clone().add(j2Axis.clone().multiplyScalar(linkStandOff));
  const linkJ3Start = pose.p3.clone().add(j3Axis.clone().multiplyScalar(linkStandOff));
  const linkJ4Start = pose.p4.clone().add(j4Axis.clone().multiplyScalar(linkStandOff));
  return {
    j2Out: pose.p2.clone().add(j2Axis.clone().multiplyScalar(shaft)),
    j3In: pose.p3.clone().add(j3Axis.clone().multiplyScalar(-shaft)),
    j3Out: pose.p3.clone().add(j3Axis.clone().multiplyScalar(shaft)),
    j4In: pose.p4.clone().add(j4Axis.clone().multiplyScalar(-shaft)),
    j4Out: pose.p4.clone().add(j4Axis.clone().multiplyScalar(shaft)),
    linkJ2Start,
    linkJ2End: linkJ2Start.clone().add(linkJ2Dir.multiplyScalar(geometry.j2ToJ3.z)),
    linkJ3Start,
    linkJ3End: linkJ3Start.clone().add(linkJ3Dir.multiplyScalar(geometry.j3ToJ4.z)),
    linkJ4Start,
    linkJ4End: linkJ4Start.clone().add(linkJ4Dir.multiplyScalar(geometry.j4ToServo1.z)),
    servo1Back: pose.servo1.clone().add(V(0, 0, -servoFace).applyQuaternion(pose.q4)),
    servo1Horn: pose.servo1.clone().add(V(0, 0, servoFace).applyQuaternion(pose.q4)),
    servo2Back: pose.servo2.clone().add(V(0, -servoFace, 0).applyQuaternion(pose.qServo1)),
    servo2Horn: pose.servo2.clone().add(V(0, servoFace, 0).applyQuaternion(pose.qServo1)),
    j2Axis,
    j3Axis,
    j4Axis,
    servo1Axis,
    servo2Axis,
  };
}

function updateHubs(attach) {
  clearGroup(parts.hubGroup);
  const metal = mat(colors.servoHorn, 0.34, 0.24);
  const dark = mat(colors.bracket, 0.48, 0.08);
  const adapter = mat(colors.bracketGrey, 0.48, 0.1);
  const washer = mat(0xddddda, 0.32, 0.2);

  addCylinderAlong(parts.hubGroup, 15, 9, attach.j2Out, attach.j2Axis, metal);
  addCylinderAlong(parts.hubGroup, 15, 9, attach.j3In, attach.j3Axis, metal);
  addCylinderAlong(parts.hubGroup, 15, 9, attach.j3Out, attach.j3Axis, metal);
  addCylinderAlong(parts.hubGroup, 15, 9, attach.j4In, attach.j4Axis, metal);
  addCylinderAlong(parts.hubGroup, 15, 9, attach.j4Out, attach.j4Axis, metal);
  addCylinderAlong(parts.hubGroup, 12, 7, attach.servo1Horn, attach.servo1Axis, washer);
  addCylinderAlong(parts.hubGroup, 12, 7, attach.servo2Horn, attach.servo2Axis, washer);

  addClevisPlate(parts.hubGroup, attach.j2Out, attach.j2Axis, adapter);
  addClevisPlate(parts.hubGroup, attach.j3In, attach.j3Axis, adapter);
  addClevisPlate(parts.hubGroup, attach.j3Out, attach.j3Axis, adapter);
  addClevisPlate(parts.hubGroup, attach.j4In, attach.j4Axis, adapter);
  addClevisPlate(parts.hubGroup, attach.j4Out, attach.j4Axis, adapter);

  addConnectorBar(parts.hubGroup, attach.j2Out, attach.linkJ2Start, 10, 8, adapter);
  addConnectorBar(parts.hubGroup, attach.j3Out, attach.linkJ3Start, 10, 8, adapter);
  addConnectorBar(parts.hubGroup, attach.j4Out, attach.linkJ4Start, 10, 8, adapter);
  addDoglegConnector(parts.hubGroup, attach.linkJ2End, attach.j3In, 10, 8, adapter);
  addDoglegConnector(parts.hubGroup, attach.linkJ3End, attach.j4In, 8, 6, adapter);
  addDoglegConnector(parts.hubGroup, attach.linkJ4End, attach.servo1Back, 10, 8, adapter);
  addConnectorSegmentFromEnd(parts.hubGroup, attach.linkJ4End, attach.servo1Back, 20, 8, 6, dark);
  addDoglegConnector(parts.hubGroup, attach.servo1Horn, attach.servo2Back, 8, 6, metal);
}

function updateCables(pose) {
  const offsets = [V(-18, -10, -4), V(18, -8, -1), V(5, -18, 2)];
  const colors = [0, 1, 2];
  for (const i of colors) {
    const o = offsets[i];
    const slack = V(i * 11 - 8, -28 - i * 8, -38);
    const points = [
      pose.p1.clone().add(o),
      pose.p2.clone().add(o).add(V(0, -18, 0)),
      pose.p3.clone().add(o).add(slack),
      pose.p4.clone().add(o).add(V(0, -10, -12)),
      pose.servo1.clone().add(o).add(V(0, -8, -16)),
      pose.trayOrigin.clone().add(o).add(V(0, -12, -8)),
    ];
    parts.cableLines[i].geometry.setFromPoints(points);
  }
}

function writeReadouts(pose) {
  for (const id of ["j1", "j2", "j3", "j4", "s1", "s2"]) {
    document.getElementById(`${id}-out`).textContent = `${state[id]} deg`;
  }
  document.getElementById("pose-readout").textContent =
    `Tepsi ucu x=${pose.trayCenter.x.toFixed(0)} y=${pose.trayCenter.y.toFixed(0)} z=${pose.trayCenter.z.toFixed(0)} mm`;
  document.getElementById("normal-readout").textContent =
    `x=${pose.trayUp.x.toFixed(2)} y=${pose.trayUp.y.toFixed(2)} z=${pose.trayUp.z.toFixed(2)}`;
  renderGlobalPositions(pose);
}

function renderGlobalPositions(pose) {
  const rows = [
    ["J1 NEMA", pose.p1],
    ["J2 NEMA", pose.p2],
    ["J3 NEMA", pose.p3],
    ["J4 NEMA", pose.p4],
    ["S1 servo", pose.servo1],
    ["S2 servo", pose.servo2],
    ["Tutacak", pose.trayOrigin],
    ["Tepsi uc orta", pose.trayCenter],
  ];
  document.getElementById("global-position-list").innerHTML = rows
    .map(([name, point]) => `<div class="measurement-item"><strong>${name}</strong><span>${pointCmText(point)}</span></div>`)
    .join("");
}

function pointCmText(point) {
  return `x=${(point.x / 10).toFixed(1)} y=${(point.y / 10).toFixed(1)} z=${(point.z / 10).toFixed(1)} cm`;
}

function updateMeasurements(pose) {
  const rows = buildMeasurements(pose);
  renderMeasurementList(rows);
  clearGroup(parts.measurementGroup);
  parts.measurementGroup.visible = state.showMeasurements;
  if (!state.showMeasurements) return;

  for (const row of rows) {
    if (row.from && row.to) addMeasurementLine(row);
  }
}

function buildMeasurements(pose) {
  const tray = geometry.tray;
  const qTray = pose.qTray;
  const localTrayPoint = (x, y, z) => pose.trayOrigin.clone().add(V(x, y, z).applyQuaternion(qTray));
  const trayWidthCenter = localTrayPoint(tray.centerX, tray.rearY + tray.length, tray.rimHeight + 18);
  const trayDepthCenter = localTrayPoint(tray.centerX + tray.width / 2 + 18, tray.rearY + tray.length / 2, tray.rimHeight + 15);
  const trayHeightBase = localTrayPoint(tray.centerX - tray.width / 2 - 18, tray.rearY, 0);

  return [
    {
      name: "Platform X",
      label: "500 mm X",
      value: "X ekseni 500 mm",
      from: V(0, -24, 6),
      to: V(500, -24, 6),
      color: colors.x,
      labelOffset: V(0, -16, 18),
    },
    {
      name: "Platform Y",
      label: "500 mm Y",
      value: "Y ekseni 500 mm",
      from: V(-24, 0, 10),
      to: V(-24, 500, 10),
      color: colors.y,
      labelOffset: V(-24, 0, 16),
    },
    {
      name: "J1 merkezi",
      value: "x80 y80 z100",
    },
    {
      name: "J1 -> J2",
      label: "X-40 Z60",
      value: measurementValue(geometry.j1ToJ2),
      from: pose.p1,
      to: pose.p2,
      color: colors.z,
      labelOffset: V(24, 0, 0),
    },
    {
      name: "J2 -> J3",
      label: "X40 Z180",
      value: measurementValue(geometry.j2ToJ3),
      from: pose.p2,
      to: pose.p3,
      color: 0x218a70,
      labelOffset: V(34, 12, 0),
    },
    {
      name: "J3 -> J4",
      label: "X-40 Z180",
      value: measurementValue(geometry.j3ToJ4),
      from: pose.p3,
      to: pose.p4,
      color: 0x218a70,
      labelOffset: V(34, -12, 0),
    },
    {
      name: "J4 -> S1",
      label: "X30 Y-20 Z140",
      value: measurementValue(geometry.j4ToServo1),
      from: pose.p4,
      to: pose.servo1,
      color: 0x9a5c18,
      labelOffset: V(38, -10, 0),
    },
    {
      name: "S1 -> S2",
      label: "X15 Z60",
      value: measurementValue(geometry.servo1ToServo2),
      from: pose.servo1,
      to: pose.servo2,
      color: 0x8a3fa0,
      labelOffset: V(42, 0, 8),
    },
    {
      name: "S2 -> Tepsi merkez",
      label: "X-15 Y80 Z60",
      value: measurementValue(geometry.servo2ToTrayCenter),
      from: pose.servo2,
      to: pose.trayCenter,
      color: 0x8a3fa0,
      labelOffset: V(36, 0, 0),
    },
    {
      name: "Tepsi -> Kamera lens",
      label: "X80",
      value: measurementValue(geometry.trayCenterToCameraLens),
      from: pose.trayCenter,
      to: pose.cameraLens,
      color: 0xc02e6e,
      labelOffset: V(0, 18, 12),
    },
    {
      name: "Tepsi genislik",
      label: "genislik 195",
      value: "yatay genislik 195 mm",
      from: trayWidthCenter.clone().add(V(-tray.width / 2, 0, 0).applyQuaternion(qTray)),
      to: trayWidthCenter.clone().add(V(tray.width / 2, 0, 0).applyQuaternion(qTray)),
      color: colors.trayGreen,
      labelOffset: V(0, 0, 28),
    },
    {
      name: "Tepsi derinlik",
      label: "derinlik 100",
      value: "ileri-geri derinlik 100 mm",
      from: trayDepthCenter.clone().add(V(0, -tray.length / 2, 0).applyQuaternion(qTray)),
      to: trayDepthCenter.clone().add(V(0, tray.length / 2, 0).applyQuaternion(qTray)),
      color: colors.trayGreen,
      labelOffset: V(16, 0, 22),
    },
    {
      name: "Tepsi yukseklik",
      label: "H25",
      value: "25 mm",
      from: trayHeightBase,
      to: trayHeightBase.clone().add(V(0, 0, tray.rimHeight).applyQuaternion(qTray)),
      color: colors.trayGreen,
      labelOffset: V(-18, 0, 12),
    },
  ];
}

function measurementValue(vector) {
  return `dx=${fmt(vector.x)} dy=${fmt(vector.y)} dz=${fmt(vector.z)} | L=${fmt(vector.length())} mm`;
}

function fmt(value) {
  return Number.isInteger(value) ? String(value) : value.toFixed(1);
}

function renderMeasurementList(rows) {
  const list = document.getElementById("measurement-list");
  list.innerHTML = rows
    .map((row) => `<div class="measurement-item"><strong>${row.name}</strong><span>${row.value}</span></div>`)
    .join("");
}

function addMeasurementLine(row) {
  const from = row.from.clone();
  const to = row.to.clone();
  const material = new THREE.LineBasicMaterial({ color: row.color ?? 0x33383b });
  const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([from, to]), material);
  parts.measurementGroup.add(line);

  const endMat = mat(row.color ?? 0x33383b, 0.45, 0.1);
  for (const point of [from, to]) {
    const dot = new THREE.Mesh(new THREE.SphereGeometry(4, 16, 10), endMat);
    dot.position.copy(point);
    parts.measurementGroup.add(dot);
  }

  const mid = from.clone().add(to).multiplyScalar(0.5).add(row.labelOffset ?? V(0, 0, 18));
  const label = makeTextSprite(row.label, mid, row.color ?? 0x33383b);
  label.scale.set(112, 28, 1);
  parts.measurementGroup.add(label);
}

function clearGroup(group) {
  while (group.children.length) {
    const child = group.children.pop();
    if (child.geometry) child.geometry.dispose();
    if (child.material?.map) child.material.map.dispose();
    if (child.material) child.material.dispose();
  }
}

function makeTrayGroup() {
  const group = new THREE.Group();
  const tray = geometry.tray;
  const green = mat(colors.trayGreen, 0.58);
  const inner = mat(colors.trayInner, 0.7);

  const cx = tray.centerX;
  addBox(group, [tray.width, tray.length, tray.floorThickness], [cx, tray.length / 2 + tray.rearY, 0], inner);
  addBox(group, [tray.rimThickness, tray.length, tray.rimHeight], [cx - tray.width / 2 + tray.rimThickness / 2, tray.length / 2 + tray.rearY, tray.rimHeight / 2], green);
  addBox(group, [tray.rimThickness, tray.length, tray.rimHeight], [cx + tray.width / 2 - tray.rimThickness / 2, tray.length / 2 + tray.rearY, tray.rimHeight / 2], green);
  addBox(group, [tray.width, tray.rimThickness, tray.rimHeight], [cx, tray.rearY + tray.rimThickness / 2, tray.rimHeight / 2], green);
  addBox(group, [tray.width, tray.rimThickness, tray.rimHeight], [cx, tray.rearY + tray.length - tray.rimThickness / 2, tray.rimHeight / 2], green);

  addBox(group, [150, 76, 4], [cx, tray.rearY + tray.length * 0.52, 8], mat(0x1d2226, 0.45, 0.12, 0.42));
  addBox(group, [105, 74, 8], [cx, tray.rearY - 18, -18], mat(colors.wood, 0.55));

  for (const x of [-24, 0, 24]) {
    for (const y of [-42, -12]) {
      const bolt = new THREE.Mesh(new THREE.CylinderGeometry(4.5, 4.5, 3, 18), mat(colors.bolt, 0.35, 0.25));
      bolt.rotation.x = Math.PI / 2;
      bolt.position.set(cx + x, tray.rearY + y, -12);
      bolt.castShadow = true;
      group.add(bolt);
    }
  }

  addBox(group, [4, 46, 60], [cx - 25, -18, -24], mat(colors.bracketGrey, 0.48, 0.08));
  addBox(group, [4, 46, 60], [cx + 25, -18, -24], mat(colors.bracketGrey, 0.48, 0.08));
  addBox(group, [50, 12, 8], [cx, 8, -12], mat(colors.bracketGrey, 0.48, 0.08));
  addCylinder(group, 9, 70, [cx, 0, -18], mat(colors.bracketGrey, 0.4), "z");

  return group;
}

function makeMotorGroup() {
  const group = new THREE.Group();
  const body = mat(colors.motor, 0.44, 0.08);
  const cap = mat(colors.motorCap, 0.48, 0.16);
  const darkCap = mat(0x24272b, 0.5, 0.05);
  const metal = mat(0xb8bcb7, 0.35, 0.22);
  const bolt = mat(colors.bolt, 0.38, 0.22);

  addBox(group, [42, 47, 42], [0, 0, 0], body);
  addBox(group, [44, 3.5, 44], [0, 24.5, 0], cap);
  addBox(group, [44, 3.5, 44], [0, -24.5, 0], cap);
  addBox(group, [30, 49, 30], [0, 0, 0], darkCap);

  addCylinder(group, 14, 7, [0, 29, 0], cap, "y", 32);
  addCylinder(group, 4, 26, [0, 42, 0], metal, "y", 24);
  addCylinder(group, 7, 8, [0, -30, 0], darkCap, "y", 24);

  for (const x of [-15.5, 15.5]) {
    for (const z of [-15.5, 15.5]) {
      addCylinder(group, 2.1, 2.8, [x, 27.4, z], bolt, "y", 16);
      addCylinder(group, 2.1, 2.8, [x, -27.4, z], bolt, "y", 16);
    }
  }

  addBox(group, [7, 28, 3], [-23, 0, 15], darkCap);
  addBox(group, [7, 28, 3], [23, 0, 15], darkCap);
  addBox(group, [7, 28, 3], [-23, 0, -15], darkCap);
  addBox(group, [7, 28, 3], [23, 0, -15], darkCap);

  const wire = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints([V(13, -31, -10), V(24, -48, -14), V(36, -62, -18)]),
    new THREE.LineBasicMaterial({ color: colors.cableDark })
  );
  group.add(wire);
  return group;
}

function addMG996RServo(parent, position, outputAxis) {
  const servo = makeMG996RServo(outputAxis);
  servo.position.set(position[0], position[1], position[2]);
  parent.add(servo);
  return servo;
}

function makeMG996RServo(outputAxis = "y") {
  const group = new THREE.Group();
  const body = mat(colors.servoBody, 0.45, 0.04);
  const cap = mat(colors.servoCase, 0.5, 0.06);
  const label = mat(colors.servoLabel, 0.44, 0.02);
  const metal = mat(colors.servoHorn, 0.38, 0.18);
  const bolt = mat(colors.bolt, 0.35, 0.22);

  addBox(group, [41, 20, 34], [0, -15, -12], body);
  addBox(group, [43, 22, 7], [0, -15, 5], cap);
  addBox(group, [43, 22, 5], [0, -15, -30], cap);
  addBox(group, [57, 24, 5], [0, -15, -3], cap);
  addBox(group, [28, 2, 22], [0, -26.2, -13], label);

  addCylinder(group, 9.5, 5, [0, 2.5, 0], metal, "y", 28);
  addCylinder(group, 4.2, 12, [0, 8, 0], metal, "y", 24);
  addBox(group, [50, 5, 5], [0, 13, 0], metal);
  addCylinder(group, 3.4, 6, [-22, 13, 0], metal, "y", 18);
  addCylinder(group, 3.4, 6, [22, 13, 0], metal, "y", 18);

  for (const x of [-24, 24]) {
    addCylinder(group, 2.4, 2.8, [x, -3, -3], bolt, "y", 16);
    addCylinder(group, 2.4, 2.8, [x, -27, -3], bolt, "y", 16);
  }

  const wire = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints([V(12, -26, -24), V(22, -42, -31), V(30, -58, -35)]),
    new THREE.LineBasicMaterial({ color: colors.cableOrange })
  );
  group.add(wire);

  if (outputAxis === "z") {
    group.quaternion.setFromUnitVectors(V(0, 1, 0), V(0, 0, 1));
  } else if (outputAxis === "x") {
    group.quaternion.setFromUnitVectors(V(0, 1, 0), V(1, 0, 0));
  }
  group.userData.baseQuaternion = group.quaternion.clone();

  return group;
}

function makeUBracket() {
  const group = new THREE.Group();
  addBox(group, [7, 72, 78], [-30, 0, 0], mat(colors.bracketGrey, 0.52));
  addBox(group, [7, 72, 78], [30, 0, 0], mat(colors.bracketGrey, 0.52));
  addBox(group, [60, 10, 10], [0, 34, -34], mat(colors.bracketGrey, 0.52));
  return group;
}

function placeMotor(group, position, quaternion, axis) {
  group.position.copy(position);
  group.quaternion.copy(quaternion);
  if (axis === "z") {
    group.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), Math.PI / 2));
  } else if (axis === "-y") {
    group.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), Math.PI));
  }
}

function placeServo(group, position, frameQuaternion) {
  group.position.copy(position);
  group.quaternion.copy(frameQuaternion).multiply(group.userData.baseQuaternion);
}

function placeBracket(group, position, quaternion, zOffset) {
  group.position.copy(position.clone().add(V(0, 0, zOffset * 0.02)));
  group.quaternion.copy(quaternion);
}

function setBoxBetween(part, a, b) {
  const dir = b.clone().sub(a);
  const len = Math.max(0.001, dir.length());
  part.mesh.position.copy(a.clone().add(b).multiplyScalar(0.5));
  part.mesh.scale.set(part.w, len, part.d);
  part.mesh.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize());
}

function hideBox(part) {
  part.mesh.position.set(100000, 100000, 100000);
  part.mesh.scale.set(0.001, 0.001, 0.001);
}

function addConnectorBar(group, a, b, width, depth, material) {
  const dir = b.clone().sub(a);
  const len = Math.max(0.001, dir.length());
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(width, 1, depth), material);
  mesh.position.copy(a.clone().add(b).multiplyScalar(0.5));
  mesh.scale.set(1, len, 1);
  mesh.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize());
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function addConnectorSegmentFromEnd(group, a, b, length, width, depth, material) {
  const dir = b.clone().sub(a);
  const len = Math.max(0.001, dir.length());
  const clamped = Math.min(length, len);
  const start = b.clone().sub(dir.normalize().multiplyScalar(clamped));
  return addConnectorBar(group, start, b, width, depth, material);
}

function addDoglegConnector(group, a, b, width, depth, material) {
  const mid = V(b.x, b.y, a.z);
  addConnectorBar(group, a, mid, width, depth, material);
  addConnectorBar(group, mid, b, width, depth, material);
}

function updateAxis(helper, origin, localAxis, frameQuat) {
  helper.position.copy(origin);
  helper.setDirection(localAxis.clone().applyQuaternion(frameQuat).normalize());
}

function addSimpleWall() {
  const wallMat = mat(0xf3f3ef, 0.9, 0, 0.42);
  wallMat.side = THREE.DoubleSide;
  const wallBack = new THREE.Mesh(new THREE.PlaneGeometry(740, 760), wallMat);
  wallBack.position.set(250, 535, 365);
  wallBack.rotation.x = Math.PI / 2;
  scene.add(wallBack);

  const wallSide = new THREE.Mesh(new THREE.PlaneGeometry(620, 760), wallMat);
  wallSide.position.set(-5, 250, 365);
  wallSide.rotation.y = Math.PI / 2;
  scene.add(wallSide);
}

function addBaseAssembly() {
  addCylinderBetween(V(80, 80, 0), V(80, 80, 82), 40, colors.baseGrey);
  addCylinderBetween(V(80, 80, 78), V(80, 80, 104), 46, colors.baseGrey);
  addCylinderBetween(V(80, 80, 16), V(80, 80, 82), 28, colors.baseDark);
  addBoltCircle(V(80, 80, 105), 33, 6);
}

function addBoltCircle(center, radius, count) {
  for (let i = 0; i < count; i += 1) {
    const a = (i / count) * Math.PI * 2;
    const bolt = new THREE.Mesh(new THREE.CylinderGeometry(3.8, 3.8, 4, 16), mat(colors.bolt, 0.35, 0.2));
    bolt.rotation.x = Math.PI / 2;
    bolt.position.set(center.x + Math.cos(a) * radius, center.y + Math.sin(a) * radius, center.z);
    bolt.castShadow = true;
    scene.add(bolt);
  }
}

function addCylinderBetween(a, b, radius, color) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 1, 36), mat(color, 0.55));
  mesh.castShadow = true;
  const dir = b.clone().sub(a);
  const len = Math.max(0.001, dir.length());
  mesh.position.copy(a.clone().add(b).multiplyScalar(0.5));
  mesh.scale.set(1, len, 1);
  mesh.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize());
  scene.add(mesh);
}

function addWorldAxes() {
  const origin = V(20, 20, 8);
  scene.add(new THREE.ArrowHelper(V(1, 0, 0), origin, 100, colors.x, 18, 10));
  scene.add(new THREE.ArrowHelper(V(0, 1, 0), origin, 100, colors.y, 18, 10));
  scene.add(new THREE.ArrowHelper(V(0, 0, 1), origin, 100, colors.z, 18, 10));
  labels.add(makeTextSprite("+X", V(132, 20, 18), colors.x));
  labels.add(makeTextSprite("+Y", V(20, 132, 18), colors.y));
  labels.add(makeTextSprite("+Z", V(20, 20, 122), colors.z));
}

function addUserArrow() {
  const origin = V(360, 390, 12);
  scene.add(new THREE.ArrowHelper(V(0, 1, 0), origin, 85, 0x7b4b21, 18, 10));
  labels.add(makeTextSprite("kullanici +Y", V(360, 486, 22), 0x7b4b21));
}

function makeGrid(size, step) {
  const vertices = [];
  for (let v = 0; v <= size; v += step) {
    vertices.push(0, v, 0.6, size, v, 0.6);
    vertices.push(v, 0, 0.6, v, size, 0.6);
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
  return new THREE.LineSegments(geom, new THREE.LineBasicMaterial({ color: colors.grid }));
}

function addBox(group, size, position, material) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[1], size[2]), material);
  mesh.position.set(position[0], position[1], position[2]);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function addCylinder(group, radius, length, position, material, axis = "y", segments = 24) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, segments), material);
  if (axis === "x") {
    mesh.quaternion.setFromUnitVectors(V(0, 1, 0), V(1, 0, 0));
  } else if (axis === "z") {
    mesh.quaternion.setFromUnitVectors(V(0, 1, 0), V(0, 0, 1));
  }
  mesh.position.set(position[0], position[1], position[2]);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function addCylinderAlong(group, radius, length, position, axisVector, material, segments = 28) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, segments), material);
  mesh.quaternion.setFromUnitVectors(V(0, 1, 0), axisVector.clone().normalize());
  mesh.position.copy(position);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function addClevisPlate(group, center, axisVector, material) {
  const axis = axisVector.clone().normalize();
  const side = Math.abs(axis.dot(V(0, 0, 1))) > 0.8 ? V(1, 0, 0) : V(0, 0, 1);
  const up = new THREE.Vector3().crossVectors(axis, side).normalize();
  const width = new THREE.Vector3().crossVectors(up, axis).normalize();
  const baseQuat = new THREE.Matrix4().makeBasis(width, axis, up);
  const q = new THREE.Quaternion().setFromRotationMatrix(baseQuat);
  const plate = new THREE.Mesh(new THREE.BoxGeometry(42, 5, 18), material);
  plate.position.copy(center.clone().add(up.clone().multiplyScalar(18)));
  plate.quaternion.copy(q);
  plate.castShadow = true;
  plate.receiveShadow = true;
  group.add(plate);
  return plate;
}

function mat(color, roughness = 0.5, metalness = 0.0, opacity = 1.0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness,
    transparent: opacity < 1,
    opacity,
  });
}

function makeTextSprite(text, position, color = 0x20242a) {
  const canvasEl = document.createElement("canvas");
  canvasEl.width = 512;
  canvasEl.height = 128;
  const ctx = canvasEl.getContext("2d");
  ctx.clearRect(0, 0, canvasEl.width, canvasEl.height);
  ctx.fillStyle = "rgba(255,255,255,0.86)";
  ctx.strokeStyle = "rgba(20,24,28,0.16)";
  roundRect(ctx, 8, 26, 496, 72, 12);
  ctx.fill();
  ctx.stroke();
  ctx.font = "700 42px Arial, Helvetica, sans-serif";
  ctx.fillStyle = `#${color.toString(16).padStart(6, "0")}`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, 256, 63);

  const texture = new THREE.CanvasTexture(canvasEl);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true }));
  sprite.position.copy(position);
  sprite.scale.set(92, 23, 1);
  return sprite;
}

function roundRect(ctx, x, y, width, height, radius) {
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.arcTo(x + width, y, x + width, y + height, radius);
  ctx.arcTo(x + width, y + height, x, y + height, radius);
  ctx.arcTo(x, y + height, x, y, radius);
  ctx.arcTo(x, y, x + width, y, radius);
  ctx.closePath();
}

function resize() {
  const rect = canvas.getBoundingClientRect();
  renderer.setSize(rect.width, rect.height, false);
  camera.aspect = rect.width / Math.max(1, rect.height);
  camera.updateProjectionMatrix();
}

function animate() {
  resize();
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(animate);
}
