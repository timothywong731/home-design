import * as T from 'three';

const sphere = new T.SphereGeometry(1, 24, 16);

function oval(parent, material, x, y, z, w, h, d) {
  const mesh = new T.Mesh(sphere, material);
  mesh.position.set(x, y, z);
  mesh.scale.set(w, h, d);
  parent.add(mesh);
  return mesh;
}

function sweep(parent, material, radius, points, sides = 6) {
  const path = new T.CatmullRomCurve3(points.map((p) => new T.Vector3(...p)));
  const mesh = new T.Mesh(new T.TubeGeometry(path, points.length * 3, radius, sides), material);
  parent.add(mesh);
  return mesh;
}

const shade = document.createElement('canvas');
shade.width = shade.height = 128;
const ctx = shade.getContext('2d'), grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
grad.addColorStop(0, '#120a06ed'); grad.addColorStop(.65, '#120a0699'); grad.addColorStop(1, '#120a0600');
ctx.fillStyle = grad; ctx.fillRect(0, 0, 128, 128);
const shadowMat = new T.MeshBasicMaterial({ map: new T.CanvasTexture(shade), transparent: true, depthWrite: false });
function shadow(parent, y, w, d) {
  const m = new T.Mesh(new T.PlaneGeometry(w, d).rotateX(-Math.PI / 2), shadowMat);
  m.position.y = y;
  m.userData.huntEffect = true;
  parent.add(m);
}

// Sample the actual surface, combing the coat back from the muzzle, down the cheeks
// and out from the spine. Each tapered strand inherits its follicle's pigment.
function groom(mesh, kind, density, length) {
  const { index, attributes: { position, normal, color } } = mesh.geometry;
  const count = Math.floor(index.count / 3 * density);
  const xyz = new Float32Array(count * 9), rgb = new Uint16Array(count * 9), normals = new Int8Array(count * 9);
  const rand = T.MathUtils.seededRandom, p = new T.Vector3(), n = new T.Vector3(), dir = new T.Vector3();
  const side = new T.Vector3(), tmp = new T.Vector3(), pigment = new T.Vector3();
  const channels = [[position, p], [normal, n], [color, pigment]];
  let k = 0;
  for (let i = 0; i < count; i++) {
    const tri = Math.floor(rand() * index.count / 3) * 3;
    const a = index.getX(tri), b = index.getX(tri+1), c = index.getX(tri+2);
    const u = Math.sqrt(rand()), v = rand()*u;
    for (const [attr, out] of channels) {
      out.fromBufferAttribute(attr, a).multiplyScalar(1-u)
        .addScaledVector(tmp.fromBufferAttribute(attr, b), u-v).addScaledVector(tmp.fromBufferAttribute(attr, c), v);
    }
    n.normalize();
    const { x, y, z } = p;
    let scale = length * (.52 + rand()*.87);
    if (kind === 'head') {
      const eye = Math.hypot((Math.abs(x)-.023)/.013, (y-.004-.24*(Math.abs(x)-.023))/.009);
      if (z > .03 && eye < 1) continue;
      if (z > .061 && Math.abs(x) < .012 && y < -.013) scale *= .16;
      // Short hair at the bridge and eyelids. Longer sideburns follow the cheek.
      scale *= T.MathUtils.clamp(1.27-z*14+Math.abs(x)*7, .22, 1.4);
      dir.set(x*21, y > .003 ? .86 : y*23+.14, -.72);
      if (z > .036 && eye < 1.55) { scale *= .5; dir.set(Math.sign(x), .25, -.44); }
    } else if (kind === 'ear') {
      dir.set(-Math.sign(x)*.72, 1, .31);
      scale *= z > -.007 && rand() < .14 ? 3.1 : .45;
    } else if (kind === 'paw') {
      dir.set(x*21, -.32, 1);
    } else if (kind === 'tail') {
      dir.set(-.12, -.4, 1);
    } else {
      if (n.y < -.64) continue;
      const small = kind === 'mouse';
      dir.set(x*(small ? 20 : 6), -.7, !small && z > .114 && y < .05 ? .65 : -1);
      if (small && z > .04) scale *= .43;
      if (!small && y < .04) scale *= .63;
      if (!small && z > .114 && y > .06) dir.set(x+.025, -.65, -.05);
    }
    dir.addScaledVector(n, -dir.dot(n)).normalize();
    dir.addScaledVector(n, .23+rand()*.33).add(tmp.set(rand()-.5,rand()-.5,rand()-.5).multiplyScalar(.52));
    side.crossVectors(dir,n).setLength(.000095 + .00013*rand());
    dir.setLength(scale);
    const shade = .53+rand()*.98;
    if (kind === 'ear' && scale > .008) pigment.lerp(tmp.set(.77,.69,.58),rand());
    if (rand() < (mesh.name.startsWith('Mitchell') ? .17 : .026)) pigment.addScalar(.14*rand());
    for (let j = -1; j <= 1; j++) {
      const q = tmp.copy(p);
      if (j === 1) q.add(dir);
      else q.addScaledVector(side, j ? -1 : 1);
      q.toArray(xyz,k);
      for (let h = 0; h < 3; h++) {
        rgb[k] = Math.min(65535,pigment.getComponent(h)*65535*shade*(j === 1 ? 1.25 : .79));
        normals[k++] = n.getComponent(h)*127;
      }
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.BufferAttribute(xyz.subarray(0,k),3));
  g.setAttribute('normal', new T.BufferAttribute(normals.subarray(0,k),3,true));
  g.setAttribute('color', new T.BufferAttribute(rgb.subarray(0,k),3,true));
  const m = mesh.material.clone();
  m.side = T.DoubleSide;
  // Strands are ribbons. Light both sides with the underlying skin normal.
  m.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_begin>',
      '#include <normal_fragment_begin>\nnormal *= faceDirection;')
      .replace('#include <opaque_fragment>', `
        float sheen = pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 3.0);
        outgoingLight += vec3(0.028, 0.032, 0.038) * sheen * smoothstep(-0.3,0.9,normal.y) * envMapIntensity;
        #include <opaque_fragment>`);
  };
  const hairs = new T.Mesh(g, m);
  hairs.raycast = () => {};
  mesh.add(hairs);
  return m;
}

// Curved cornea with a fibrous iris and a vertical pupil. The moving lids expose
// a changing portion of the iris without stretching the pupil during a blink.
function felineEye(head, s, tux, mat) {
  const size = 256, pixels = new Uint8Array(size*size*4);
  const iris = tux ? [192,174,115] : [151,157,132];
  for (let i=0; i<size*size; i++) {
    const x = (i%size-128)/89, y = (Math.floor(i/size)-128)/89;
    const r = Math.hypot(x,y), a = Math.atan2(y,x);
    const fibres = .11*Math.sin(121*a+3*r)+.08*Math.sin(67*a-7*r)+.06*Math.sin(239*a+13*r);
    const t = (.91 + fibres + .07*Math.sin(r*24+a*3) + T.MathUtils.seededRandom()*.13)
      * T.MathUtils.clamp((1.09-r)*6,0,1) * (1-.42*y);
    const pupil = Math.hypot(x/(tux ? .39 : .54),(y-.035)/.71) < 1;
    for (let j=0;j<3;j++) pixels[i*4+j] = pupil ? 6 : Math.min(255,17+iris[j]*t);
    pixels[i*4+3] = 255;
  }
  const map = new T.DataTexture(pixels,size,size);
  map.colorSpace = T.SRGBColorSpace; map.magFilter = T.LinearFilter; map.needsUpdate = true;
  const geom = new T.PlaneGeometry(1,1,48,16);
  if (s < 0) geom.index.array.reverse();
  const { position, uv, normal } = geom.attributes;
  const eye = new T.Mesh(geom,mat(0xffffff,{ map, roughness:.21, vertexColors:true }));
  // A sharp reflection of the window panes over the blurred room probe.
  eye.material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
      vec3 r = reflect(-normalize(vViewPosition), normal);
      vec2 pane = (r.xy - vec2(-0.24,0.43)) * vec2(5.6,7.3);
      float glass = (1.0 - smoothstep(.27,1.1,max(abs(pane.x),abs(pane.y)))) * smoothstep(0.,.17,abs(pane.x));
      outgoingLight += vec3(.63,.78,1.) * (.18*glass + .037*smoothstep(.15,.85,r.y)) * max(0.,r.z) * envMapIntensity;
      #include <opaque_fragment>`);
  };
  const colors = new T.BufferAttribute(new Float32Array(position.count*3),3);
  geom.setAttribute('color',colors);
  head.add(eye);
  let last;
  function blink(open) {
    if (Math.abs(last-open)<.005) return;
    last = open;
    for (let i=0; i<position.count; i++) {
      const f = i%49/24-1, row = Math.floor(i/49)/16;
      const a = 12.4*f, span = Math.pow(Math.max(.0001,1-f*f),.75);
      const h = (8.3-row*16.6)*span*open - 1.1*(1-open);
      const z = 46-.43*a-.009*a*a + .9+3.5*(1-f*f-(h/9)**2);
      position.setXYZ(i,s*(23+a)*.001,(4+.145*a+h)*.001,z*.001);
      normal.setXYZ(i,s*(.12+.68*f),h*.077,1);
      uv.setXY(i,.5+s*(a+.7)/26,.5+h/26);
      const shade = row < .08 || row > .96 || Math.abs(f) > .94 ? .018 : (.43+.74*Math.sin(row*2.38))*open;
      colors.setXYZ(i,shade,shade,shade);
    }
    position.needsUpdate = uv.needsUpdate = normal.needsUpdate = colors.needsUpdate = true;
  }
  blink(1);
  return blink;
}

function rhinarium(head, mat, tux) {
  const g = new T.SphereGeometry(1,40,24), p = g.attributes.position;
  const colors = new T.BufferAttribute(new Float32Array(p.count*3),3);
  for (let i=0; i<p.count; i++) {
    const y = p.getY(i), x = p.getX(i)*(.77+.46*y);
    const notch = Math.exp(-Math.pow((Math.abs(x)-.52)*6,2)-Math.pow((y-.08)*4,2));
    p.setXYZ(i,.0104*x,-.019+.0052*y+.0015*Math.abs(x),.069+.0035*p.getZ(i)-.003*notch);
    const pigment = tux && x < .14+.12*Math.sin(18*y) ? [.038,.022,.021] : tux ? [.58,.22,.19] : [.24,.088,.061];
    const k = (.7+T.MathUtils.seededRandom()*.55)*(1-.97*notch);
    colors.setXYZ(i,...pigment.map(c=>c*k));
  }
  g.setAttribute('color',colors); g.computeVertexNormals();
  head.add(new T.Mesh(g,mat(0xffffff,{ vertexColors:true,roughness:.39 })));
}

export function restingCat(model, name, room, env) {
  const tux = name === 'Cameron', cat = new T.Group();
  cat.name = name;
  const mat = (color, opts) => {
    const m = new T.MeshStandardMaterial({ color, roughness: .86, ...opts });
    if (room.probe) {
      m.envMap = room.probe.tex;
      m.envMapIntensity = room.probe.k * room.bright();
      room.mats.push({ m, k: room.probe.k });
    } else m.envMap = env;
    return m;
  };
  const coat = mat(0xffffff, { vertexColors: true });
  const part = (id) => {
    const m = model.getObjectByName(name + id);
    m.material = coat;
    return m;
  };
  const body = part('Body'), head = part('Head'), ear = part('Ear');
  cat.add(body, head);
  shadow(cat, .009, .36, .48);
  const density = matchMedia('(pointer: coarse)').matches ? .55 : 1;
  for (const [mesh, kind, n, len] of [[body,'body',3.6,.012],[head,'head',2.6,.006],[ear,'ear',1.6,.005]]) {
    const m = groom(mesh, kind, density*n, len);
    if (room.probe) room.mats.push({ m, k: room.probe.k });
  }
  head.position.set(-.029, tux ? .127 : .165, .114);
  const black = mat(0x171419), whisker = mat(0xc6beac);
  rhinarium(head,mat,tux);
  const ears = [], eyes = [];
  for (const s of [-1,1]) {
    const pinna = ear.clone();
    head.add(pinna); ears.push(pinna);
    pinna.position.set(s*.041,.038,-.008);
    pinna.scale.set(s*1.05,1.07,1);
    pinna.rotation.y = s*.34;
    eyes.push(felineEye(head,s,tux,mat));
    for (let j=0;j<13;j++) {
      const rand = T.MathUtils.seededRandom;
      const x = .011+rand()*.011, y = -.022-rand()*.011;
      sweep(head, whisker, .00010+rand()*.00007, [[s*x,y,.063],[s*.038,y+.004,.074],[s*.061,y+.003-j*.0015,.075],
        [s*(.068+rand()*.03),y-.008-j*.004,.045+rand()*.032]],3);
    }
    for (let j=0; j<4; j++) sweep(head,whisker,.00009,
      [[s*.025,.022,.04],[s*(.032+j*.006),.045,.051],[s*(.044+j*.012),.074-j*.005,.044]],3);
  }
  const tail = sweep(cat, black, .017, [[.06, .05, -.151], [.002, .031, -.192], [-.098, .018, -.171],
    [-.147, .016, -.097], [-.14, .015, -.026], [-.114, .018, .045]], 14);
  const end = new T.Group();
  end.position.set(-.114, .018, .045); cat.add(end);
  const tip = sweep(end, black, .016, [[-.003, 0, -.012], [.005, 0, .023], [.003, .003, .055], [-.008, .007, .083]], 14);
  oval(end, black, -.008, .007, .083, .016, .016, .016);
  for (const segment of [tail, tip]) {
    const c = [], a = segment.geometry.attributes.position;
    for (let i = 0; i < a.count; i++) c.push(...new T.Color(!tux && segment === tail && Math.floor(i / 30) % 2 ? 0x5c554f : 0x201c19));
    segment.geometry.setAttribute('color', new T.Float32BufferAttribute(c, 3));
    segment.material = coat;
    const m = groom(segment,'tail',density*(segment === tail ? 65 : 26),.008);
    if (room.probe) room.mats.push({ m, k: room.probe.k });
  }
  cat.traverse((o) => {
    if (o.isMesh) o.userData.cat = name;
  });
  let attention = 0, yaw = tux ? .86 : .61;
  const visitor = new T.Vector3();
  return { cat, animate(t, dt, camera) {
    t += tux ? 2.6 : 0;
    cat.worldToLocal(visitor.copy(camera.position)).sub(head.position);
    const near = visitor.lengthSq() < 4;
    attention += (Number(near) - attention) * Math.min(1, dt * 3);
    const turn = near ? T.MathUtils.clamp(Math.atan2(visitor.x, visitor.z), -.95, .95) : tux ? .86 : .61;
    yaw += (turn - yaw) * Math.min(1, dt * 4);
    const breath = Math.sin(t * 2.1);
    body.scale.y = 1 + .019 * breath;
    head.position.y = (tux ? .126 : .164) + .002 * breath + .013 * attention;
    const tilt = Math.atan2(visitor.y, Math.hypot(visitor.x, visitor.z));
    head.rotation.set((tux ? .09 : .05) - attention * T.MathUtils.clamp(tilt, -.16, .82) + .03 * breath, yaw + .05 * Math.sin(t * .93), tux ? -.12 : .045, 'YXZ');
    const blink = Math.min(1, Math.abs((t % 5.1) - 2) * 8);
    eyes.forEach((eye) => { eye(.02 + (tux ? .24 + .69 * attention : .79 + .17 * attention) * blink); });
    ears.forEach((e, i) => { e.rotation.z = (i ? -1 : 1) * (.05 + .29 * Math.pow(Math.max(0, Math.sin(t * 1.5 + i)), 28)); });
    end.rotation.y = .2 * Math.sin(t * 2.5) + .14 * Math.sin(t * 4);
  } };
}

export function fieldMouse(envMap, model) {
  const mouse = new T.Group(), back = model.getObjectByName('MouseBody');
  const skin = (color, roughness=.81) => new T.MeshStandardMaterial({ color, envMap, roughness });
  const pink = skin(0xc98677), dark = skin(0x090705,.08), feet = [];
  mouse.name = 'Mouse';
  shadow(mouse,.002,.122,.2);
  back.material = skin(0xffffff); back.material.vertexColors = true;
  mouse.add(back);
  groom(back,'mouse',3,.0052);
  oval(back,pink,0,.018,.082,.0033,.0026,.003);
  const whisker = skin(0x998b7f);
  for (const s of [-1,1]) {
    const ear = new T.Group();
    back.add(ear);
    ear.position.set(s*.019,.055,.032);
    ear.rotation.set(-.36,s*.84,-s*.5);
    const shell = new T.SphereGeometry(1,32,20), p = shell.attributes.position;
    const colors = new T.BufferAttribute(new Float32Array(p.count*3),3);
    for (let i=0;i<p.count;i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const fold = Math.max(0,z)**2;
      p.setXYZ(i,x*.015*(1+.24*y),y*.018,z*.004-.006*fold-.004*y+.0008*Math.sin(7*x+2*y));
      const light = (.64+.36*T.MathUtils.seededRandom())*(.72+.22*y);
      colors.setXYZ(i,light*(.28+.45*fold),light*(.16+.13*fold),light*(.115+.12*fold));
    }
    shell.setAttribute('color',colors); shell.computeVertexNormals();
    const pinna = new T.Mesh(shell,skin(0xffffff)); pinna.material.vertexColors = true;
    ear.add(pinna);
    oval(back,dark,s*.0162,.041,.055,.0038,.0039,.0039);
    oval(back,whisker,s*.00145,.0185,.0845,.0006,.00042,.00044);
    for (const z of [-.04,.034]) {
      const foot = new T.Group();
      foot.position.set(s*(z<0 ? .025 : .016),.005,z);
      mouse.add(foot); feet.push(foot);
      oval(foot,pink,0,0,0,.006,.004,.013);
      for (let j=-2;j<=2;j++) sweep(foot,pink,.00076,[[0,0,.004],[j*.002,-.001,.012],[j*.0026,-.003,.019-.002*Math.abs(j)]]);
    }
    for (let j=0;j<9;j++) sweep(back,whisker,.000074,
      [[s*.004,.022,.073],[s*.026,.033-j*.0015,.081],[s*(.043+.009*Math.sin(j)),.045-j*.005,.068+j*.002]],3);
  }
  const tail = sweep(mouse,skin(0xb8887c),.0036,[[0,.024,0],[.008,.006,-.045],[-.015,.004,-.098],[.004,.002,-.15]],10);
  const path = tail.geometry.parameters.path, p = tail.geometry.attributes.position;
  for (let i=0;i<p.count;i++) {
    const t = Math.floor(i/11)/12;
    const v = new T.Vector3().fromBufferAttribute(p,i).lerp(path.getPointAt(t),.84*t);
    p.setXYZ(i,...v);
  }
  tail.position.z = -.071;
  mouse.traverse((o) => { o.userData.huntEffect = true; });
  return { mouse, scurry(t) {
    back.position.y = .0015+.0015*Math.sin(2*t);
    back.rotation.x = .045*Math.sin(2*t);
    tail.rotation.y = .27*Math.sin(t*.5);
    for (const foot of feet) {
      const phase = Math.sign(foot.position.x*foot.position.z);
      foot.position.y = .005+.007*Math.max(0,phase*Math.sin(t));
      foot.position.z = (foot.position.z < 0 ? -.04 : .034)+.013*phase*Math.cos(t);
    }
  } };
}

export function forepaws(envMap, model) {
  const pair = new T.Group(), paw = model.getObjectByName('Forepaw');
  const fur = new T.MeshStandardMaterial({ envMap, roughness:.95, vertexColors:true });
  paw.material = fur;
  const hairs = groom(paw,'paw',2,.005);
  pair.add(paw,paw.clone());
  return { pair, fur, hairs };
}
