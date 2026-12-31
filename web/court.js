// The 3D court, made with the three.js library. There is only one for the whole site. Each page puts it
// on its first screen and says what to show (the heat map, dots, or rallies being played). Without the
// library or a graphics card, the page uses the simpler court of common.js. The positions are in metres.
// x goes from the left wall (-5) to the right one (5), and z from the far wall (-10) to the near one
// (10).

const LIBRARY = "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js";
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const court = () => window.pbCourt ??= import(LIBRARY).then(buildCourt);

// Puts the court at the top of a page. `then` receives the court, to say what to show. Returns a function
// to remove it.
function onCourt(hero, view, then) {
  let left = false, leave = () => {};
  court().then((c) => { if (!left) { leave = c.enter(hero, view); then?.(c); } }).catch(() => {});
  return () => { left = true; leave(); };
}

function buildCourt(T) {
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const canvas = renderer.domElement, scene = new T.Scene(), camera = new T.PerspectiveCamera(30, 1, 1, 120);
  canvas.className = "gl";
  const paint = (w, h, draw) => {  // a texture drawn by hand
    const c = Object.assign(document.createElement("canvas"), { width: w, height: h });
    draw(c.getContext("2d"), w, h);
    const t = new T.CanvasTexture(c);
    t.colorSpace = T.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  };
  const add = (shape, material, x = 0, y = 0, z = 0, parent = scene) => {
    const m = new T.Mesh(shape, material);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };

  // the light, like a night match
  scene.add(new T.HemisphereLight("#cfe0ff", "#12306e", 1.5));
  const sun = new T.DirectionalLight("#ffffff", 2.4);
  sun.position.set(-9, 17, 5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 40 });
  sun.shadow.radius = 5;
  scene.add(sun);

  // the floor, with the turf, the lines and the ground around it that fades into the page
  const turf = paint(1024, 2048, (c, w, h) => {
    c.fillStyle = "#1a63dc"; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 60000; i++) {
      c.fillStyle = i % 2 ? "#ffffff12" : "#04123018";
      c.fillRect(Math.random() * w, Math.random() * h, 2, 2 + Math.random() * 7);
    }
    c.fillStyle = "#fff";
    const m = w / 10, line = 7;
    for (const z of [3.05, 16.95]) c.fillRect(0, z * m - line / 2, w, line);
    c.fillRect(w / 2 - line / 2, 3.05 * m, line, 13.9 * m);
  });
  const floor = add(new T.PlaneGeometry(10, 20), new T.MeshStandardMaterial({ map: turf, roughness: .95 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  const ground = add(new T.PlaneGeometry(60, 60), new T.MeshBasicMaterial({ transparent: true, depthWrite: false,
    map: paint(512, 512, (c, w) => {
      const g = c.createRadialGradient(w / 2, w / 2, 40, w / 2, w / 2, w / 2);
      g.addColorStop(0, "#04102bcc"); g.addColorStop(.3, "#04102b66"); g.addColorStop(1, "#04102b00");
      c.fillStyle = g; c.fillRect(0, 0, w, w);
    }) }), 0, -.16);
  ground.rotation.x = -Math.PI / 2;
  add(new T.BoxGeometry(10.5, .14, 20.5), new T.MeshStandardMaterial({ color: "#0b2f77" }), 0, -.08);

  // The glass and the metal net around the court, like a real one, with 3 m of glass at the back and 2 m
  // at the sides.
  const steel = new T.MeshStandardMaterial({ color: "#5b86dc", metalness: .2, roughness: .5 });
  const glass = new T.MeshBasicMaterial({ transparent: true, side: T.DoubleSide, depthWrite: false,
    map: paint(256, 384, (c, w, h) => {
      const g = c.createLinearGradient(0, 0, w, h);
      g.addColorStop(0, "#e6f0ff3c"); g.addColorStop(.35, "#cfe2ff14"); g.addColorStop(.5, "#ffffff40"); g.addColorStop(.56, "#cfe2ff14"); g.addColorStop(1, "#cfe2ff22");
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.strokeStyle = "#eaf3ffcc"; c.lineWidth = 4; c.strokeRect(1, 1, w - 2, h - 2);
    }) });
  const wire = (across, up, color) => {
    const t = paint(64, 64, (c) => { c.strokeStyle = color; c.lineWidth = 5; c.strokeRect(0, 0, 64, 64); });
    t.wrapS = t.wrapT = T.RepeatWrapping;
    t.repeat.set(across, up);
    return new T.MeshBasicMaterial({ map: t, transparent: true, side: T.DoubleSide, depthWrite: false });
  };
  const post = (x, z, tall) => add(new T.BoxGeometry(.055, tall, .055), steel, x, tall / 2, z);
  for (const end of [-1, 1]) {
    for (let i = 0; i < 5; i++) add(new T.PlaneGeometry(2, 3), glass, -4 + i * 2, 1.5, end * 10);
    add(new T.PlaneGeometry(10, 1), wire(60, 6, "#9dbcf566"), 0, 3.5, end * 10);
    add(new T.BoxGeometry(10.1, .07, .07), steel, 0, 4, end * 10);
    for (let i = 0; i < 6; i++) post(-5 + i * 2, end * 10, 4);
    for (const side of [-1, 1]) {
      const wall = (long, tall, y, z, material) => { add(new T.PlaneGeometry(long, tall), material, side * 5, y, end * z).rotation.y = Math.PI / 2; };
      wall(2, 3, 1.5, 9, glass);
      wall(2, 2, 1, 7, glass);
      wall(5, 3, 1.5, 3.5, wire(30, 18, "#9dbcf54d"));
      add(new T.BoxGeometry(.07, .07, 5), steel, side * 5, 3, end * 3.5);
      for (const [z, tall] of [[8, 3], [6, 3], [3.5, 3], [1, 3]]) post(side * 5, end * z, tall);
    }
  }
  // the net, lower in the middle than the walls, with its white band
  add(new T.PlaneGeometry(10, .86), wire(110, 10, "#ffffff8c"), 0, .43);
  add(new T.PlaneGeometry(10, .86), new T.MeshBasicMaterial({ color: "#04102b", transparent: true, opacity: .45, side: T.DoubleSide, depthWrite: false }), 0, .43, -.01);
  add(new T.BoxGeometry(10, .08, .03), new T.MeshStandardMaterial({ color: "#fff", emissive: "#8fa6d0" }), 0, .88);

  // four floodlights with their glow
  const glow = new T.SpriteMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, map: paint(128, 128, (c) => {
    const g = c.createRadialGradient(64, 64, 2, 64, 64, 64);
    g.addColorStop(0, "#ffffff"); g.addColorStop(.12, "#dce9ffcc"); g.addColorStop(.4, "#5f9bff3a"); g.addColorStop(1, "#1456c400");
    c.fillStyle = g; c.fillRect(0, 0, 128, 128);
  }) });
  const lights = [[-5.6, -4], [5.6, -4], [-5.6, 4], [5.6, 4]].map(([x, z]) => {
    const all = new T.Group(), light = new T.Sprite(glow);
    all.add(post(x, z, 5.6), add(new T.BoxGeometry(.3, .16, 1), new T.MeshBasicMaterial({ color: "#fff" }), x * .97, 5.6, z), light);
    light.position.set(x * .96, 5.55, z);
    light.scale.setScalar(3.2);
    scene.add(all);
    return { all, side: Math.sign(x) };
  });

  // where one player's shots were hit
  const heatMap = new T.CanvasTexture(document.createElement("canvas"));
  heatMap.colorSpace = T.SRGBColorSpace;
  const heatFloor = add(new T.PlaneGeometry(10, 10), new T.MeshBasicMaterial({ map: heatMap, transparent: true, opacity: 0, depthWrite: false }), 0, .02, 5);
  heatFloor.rotation.x = -Math.PI / 2;

  // one ball for each winner or error
  const colors = { ball: new T.Color("#dcff3c"), white: new T.Color("#ffffff") };
  const dots = new T.InstancedMesh(new T.SphereGeometry(.15, 20, 14), new T.MeshStandardMaterial({ roughness: .5, emissive: "#3a4410" }), 400);
  dots.count = 0; dots.castShadow = true; dots.frustumCulled = false;
  scene.add(dots);
  let spots = [], spotsAt = 0;

  // the players, a simple figure with a racket, that play() gives the colour of the team
  const skin = new T.MeshStandardMaterial({ color: "#e9b795", roughness: .8 }), dark = new T.MeshStandardMaterial({ color: "#07142e", roughness: .8 });
  const figures = [0, 1, 2, 3].map((i) => {
    const shirt = new T.MeshStandardMaterial({ color: "#ffffff", roughness: .75 }), body = new T.Group(), turned = new T.Group();
    const limb = (r, long, material, x, y, parent) => { const g = new T.Group(); g.position.set(x, y, 0); add(new T.CapsuleGeometry(r, long, 4, 12), material, 0, -long / 2, 0, g); parent.add(g); return g; };
    const legs = [limb(.09, .62, skin, -.12, .8, turned), limb(.09, .62, skin, .12, .8, turned)];
    add(new T.CylinderGeometry(.22, .27, .34, 18), dark, 0, .82, 0, turned);
    add(new T.CapsuleGeometry(.23, .36, 6, 18), shirt, 0, 1.2, 0, turned).scale.z = .72;
    add(new T.SphereGeometry(.15, 20, 16), skin, 0, 1.72, 0, turned);
    add(new T.SphereGeometry(.158, 20, 16, 0, 7, 0, 1.45), dark, 0, 1.74, .015, turned);
    limb(.06, .5, skin, -.31, 1.4, turned).rotation.x = -.5;
    const arm = limb(.06, .5, skin, .31, 1.4, turned);
    add(new T.CylinderGeometry(.025, .025, .2, 8), dark, 0, -.68, 0, arm);
    const face = add(new T.CylinderGeometry(.15, .15, .04, 24), new T.MeshStandardMaterial({ color: "#dcff3c", roughness: .5 }), 0, -.88, 0, arm);
    face.rotation.x = Math.PI / 2;
    face.scale.z = 1.2;
    body.add(turned);
    body.visible = false;
    turned.rotation.y = i < 2 ? 0 : Math.PI;  // each team looks at the net
    body.traverse((m) => { m.castShadow = true; });
    scene.add(body);
    return { body, turned, legs, arm, shirt, face };
  });

  // the ball and the light it leaves behind
  const ball = add(new T.SphereGeometry(.13, 24, 18), new T.MeshStandardMaterial({ color: "#dcff3c", emissive: "#7d9410", roughness: .5 }));
  ball.castShadow = true;
  const TAIL = 26, tail = new T.InstancedMesh(new T.SphereGeometry(.1, 10, 8), new T.MeshBasicMaterial({ color: "#dcff3c", transparent: true, opacity: .3, depthWrite: false }), TAIL);
  tail.frustumCulled = false;
  scene.add(tail);
  const ring = add(new T.RingGeometry(.8, 1, 48), new T.MeshBasicMaterial({ color: "#dcff3c", transparent: true, depthWrite: false }), 0, .03);
  ring.rotation.x = -Math.PI / 2;
  ball.visible = tail.visible = ring.visible = false;

  // A rally is a list of shots [figure, type, x, z] and how it ended. Here we add when each ball is hit,
  // how high, and where it bounces. The data only has where each ball was hit, so we made up the path.
  const HIGH = { smash: 2.5, overhead: 2.4, serve: .9, forehand_volley: 1.3, backhand_volley: 1.3 };
  function plan(rally) {
    let t = .7;
    const hits = rally.shots.map(([who, type, x, z], i, all) => {
      const hit = { who, type, x, z, y: HIGH[type] || .85, at: t };
      const to = all[i + 1], far = to ? Math.hypot(to[2] - x, to[3] - z) : 9;
      t += type.endsWith("lob") ? 1.75 : type === "smash" ? .62 : .62 + far * .036;
      return hit;
    });
    const last = hits.at(-1), away = Math.sign(-last.z) || 1;
    const end = rally.winner ? { x: Math.max(-4.4, Math.min(4.4, -last.x * .8 + 1)), z: away * 7.4, y: .13, at: t }
      : { x: last.x * .6, z: -away * .12, y: .5, at: last.at + .55 };
    return { ...rally, hits, end, stop: end.at + 2.4 };
  }
  // where the ball is between two points, in a curve with height `up`
  const curve = (a, b, k, up) => [a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k + 4 * up * k * (1 - k), a.z + (b.z - a.z) * k];
  function ballAt(r, t) {
    const { hits, end } = r, i = hits.findLastIndex((h) => h.at <= t);
    if (i < 0) return [hits[0].x, hits[0].y + .1, hits[0].z];
    const from = hits[i], to = hits[i + 1] || end, k = Math.min(1, (t - from.at) / (to.at - from.at));
    const lob = from.type.endsWith("lob"), up = lob ? 4.2 : from.type === "smash" ? .1 : 1.05;
    if (t > end.at) {  // after the point, the ball rolls away or falls by the net
      const s = Math.min(1.2, t - end.at);
      return r.winner ? [end.x, Math.abs(Math.sin(s * 5)) * (1.3 - s) + .13, end.z + Math.sign(end.z) * s * 2] : [end.x, Math.max(.13, end.y - 4 * s * s), end.z - Math.sign(from.z) * -s * .5];
    }
    if (!hits[i + 1] || HIGH[to.type]) return curve(from, to, k, up);  // hit before it bounces
    const turn = .74, floor = { x: from.x + (to.x - from.x) * .8, y: .13, z: from.z + (to.z - from.z) * .8 };
    return k < turn ? curve(from, floor, k / turn, up) : curve(floor, to, (k - turn) / (1 - turn), .35);
  }

  let show = null, list = [], now = 0, clock = 0, told = () => {}, tags = [], speed = 1;
  function move(t, dt) {
    show.hits.forEach((h) => { h.done = h.at <= t; });
    figures.forEach((f, i) => {
      const mine = show.hits.filter((h) => h.who === i), side = i < 2 ? 1 : -1;
      const next = mine.find((h) => h.at > t), last = mine.findLast((h) => h.at <= t);
      // the racket is at the right hand, so the player stands beside the ball
      const spot = (h) => [h.x - side * .5, Math.max(.6, Math.abs(h.z)) * side + side * .25], home = [side * (i % 2 ? 2.4 : -2.4), side * 6];
      const from = last ? spot(last) : next ? spot(next) : home, to = next ? spot(next) : from;
      const start = last ? last.at + .25 : 0, k = next && next.at > start ? Math.max(0, Math.min(1, (t - start) / (next.at - .1 - start))) : 0, e = k * k * (3 - 2 * k);
      const x = from[0] + (to[0] - from[0]) * e, z = from[1] + (to[1] - from[1]) * e;
      const run = dt ? Math.min(1, Math.hypot(x - f.body.position.x, z - f.body.position.z) / dt / 3) : 0;
      f.body.position.set(x, Math.abs(Math.sin(t * 11)) * .05 * run, z);
      f.legs.forEach((leg, n) => { leg.rotation.x = Math.sin(t * 11 + n * Math.PI) * .75 * run; });
      const near = mine.reduce((best, h) => Math.abs(h.at - t) < Math.abs(best) ? t - h.at : best, 9);  // seconds from a hit
      const high = mine.some((h) => Math.abs(h.at - t) < .5 && HIGH[h.type] > 2);
      const swing = near > -.35 && near < .4 ? (near < 0 ? -1.1 * (1 + near / .35) * 1 : -1.1 + near / .4 * 3) : 0;
      f.arm.rotation.x = high && near > -.4 && near < .3 ? 2.9 - Math.max(0, near) * 5 : .7 - swing * .6;
      f.arm.rotation.z = high ? 0 : .5 + swing * .35;
    });
    ball.position.set(...ballAt(show, t));
    for (let i = 0; i < TAIL; i++) {
      const s = Math.max(.05, 1 - i / TAIL);
      tail.setMatrixAt(i, new T.Matrix4().makeScale(s, s, s).setPosition(...ballAt(show, Math.max(0, t - i * .013))));
    }
    tail.instanceMatrix.needsUpdate = true;
    const since = t - show.end.at;
    ring.visible = since > 0 && since < 1;
    ring.position.set(show.end.x, .03, show.end.z);
    ring.scale.setScalar(.3 + since * 2);
    ring.material.opacity = 1 - since;
    if (since > 0 && !show.told) { show.told = true; told("end", now); }
  }
  const start = (i) => { now = (i + list.length) % list.length; show = plan(list[now]); clock = 0; told("start", now); };

  // The camera turns around a point. Each page has its own view, and the camera moves from one to the
  // next.
  let view = { turn: 30, tilt: 30, away: 34, x: 0, y: 0, up: 0 }, seen = { ...view }, box = null, frame = 0, before = 0, visible = true, first = true, heatOn = 0, slow = 0;
  function look() {
    const a = seen.turn * Math.PI / 180, b = seen.tilt * Math.PI / 180;
    camera.position.set(Math.sin(a) * Math.cos(b) * seen.away, Math.sin(b) * seen.away + seen.up, Math.cos(a) * Math.cos(b) * seen.away);
    camera.lookAt(0, seen.up, 0);
    lights.forEach(({ all, side }) => { all.visible = side * camera.position.x < 0; });  // never in front of the court
    const { clientWidth: w, clientHeight: h } = canvas;
    camera.setViewOffset(w, h, -seen.x * w, -seen.y * h, w, h);
  }
  const spot = new T.Vector3();
  function draw(time) {
    frame = requestAnimationFrame(draw);
    if (!visible || document.hidden) { before = 0; return; }
    const dt = before ? Math.min(.05, (time - before) / 1000) : 0;
    before = time;
    const ease = calm ? 1 : 1 - Math.exp(-dt * 3.2), drift = calm || held ? 0 : Math.sin(time / 5200) * 3.5;
    for (const key of Object.keys(view)) seen[key] += (view[key] + (key === "turn" ? drift : 0) - seen[key]) * (held ? 1 : ease);
    look();
    heatFloor.material.opacity += (heatOn - heatFloor.material.opacity) * (calm ? 1 : Math.min(1, dt * 5));
    if (spots.length) {
      const since = calm ? 9 : (time - spotsAt) / 1000;
      spots.forEach(([x, z], i) => {  // they fall on the court one after the other
        const s = Math.max(0, since - i * .5 / spots.length), y = s > .55 ? Math.abs(Math.sin((s - .55) * 9)) * Math.max(0, .35 - (s - .55) * .6) : 5 * (1 - (s / .55) ** 2);
        dots.setMatrixAt(i, new T.Matrix4().makeTranslation(x, y + .15, z));
      });
      dots.instanceMatrix.needsUpdate = true;
    }
    if (show) {
      const step = dt * speed;
      clock += step;
      if (clock > show.stop) start(now + 1);
      move(clock, step);
      const put = [];
      tags.map((tag, i) => {
        spot.copy(figures[i].body.position).setY(2.25).project(camera);
        return { tag, x: (spot.x + 1) / 2 * canvas.clientWidth, y: (1 - spot.y) / 2 * canvas.clientHeight };
      }).sort((a, b) => b.y - a.y).forEach((t) => {
        const half = t.tag.offsetWidth / 2 + 4;
        t.x = Math.max(half, Math.min(canvas.clientWidth - half, t.x));  // a whole name, also at the side of a phone  // a name goes up when it would cover another one
        for (const other of put) if (Math.abs(t.x - other.x) < (t.tag.offsetWidth + other.tag.offsetWidth) / 2 && other.y - t.y < t.tag.offsetHeight) t.y = other.y - t.tag.offsetHeight - 2;
        put.push(t);
        t.tag.style.transform = `translate(-50%,-100%) translate(${t.x}px,${t.y}px)`;
      });
    }
    renderer.render(scene, camera);
    // a slow graphics card gets fewer pixels
    slow = dt > .03 ? slow + 1 : Math.max(0, slow - 1);
    if (slow > 45 && renderer.getPixelRatio() > 1) { slow = 0; renderer.setPixelRatio(1); renderer.setSize(canvas.clientWidth, canvas.clientHeight, false); }
  }

  // Dragging turns the court. On a phone, moving up and down still scrolls the page.
  let held = null;
  canvas.onpointerdown = (e) => { held = [e.clientX, e.clientY, view.turn, view.tilt]; seen.turn = view.turn; canvas.setPointerCapture(e.pointerId); canvas.classList.add("held"); };
  canvas.onpointermove = (e) => {
    if (!held) return;
    view.turn = held[2] - (e.clientX - held[0]) / 4;
    view.tilt = Math.max(8, Math.min(88, held[3] + (e.clientY - held[1]) / 5));
  };
  canvas.onpointerup = canvas.onpointercancel = () => { held = null; canvas.classList.remove("held"); };

  const quiet = () => { list = []; show = null; ball.visible = tail.visible = ring.visible = false; figures.forEach((f) => { f.body.visible = false; }); tags.forEach((t) => t.remove()); tags = []; };
  return {
    enter(hero, views) {
      box = hero;
      hero.prepend(canvas);
      hero.classList.add("has-gl");
      const size = () => {
        const { clientWidth: w, clientHeight: h } = hero;
        if (!w || !h) return;
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        view = { up: 0, ...(w <= 1000 ? views.phone : views.wide) };
        if (w > 1000) view.away *= Math.max(1, 1.62 / (w / h));  // on a narrow window the camera is further away
      };
      const sized = new ResizeObserver(size), watched = new IntersectionObserver(([e]) => { visible = e.isIntersecting; });
      sized.observe(hero);
      watched.observe(hero);
      size();
      if (hero.clientWidth <= 1000) Object.assign(seen, view);  // on a phone the court starts in its place, below the words
      else if (first) Object.assign(seen, view, { turn: view.turn + 40, away: view.away * 1.35, tilt: view.tilt + 14 });
      first = false;
      cancelAnimationFrame(frame);
      before = 0;
      frame = requestAnimationFrame(draw);
      return () => { sized.disconnect(); watched.disconnect(); if (box === hero) { cancelAnimationFrame(frame); canvas.remove(); } };
    },
    heat(from) {  // a canvas with the heat of the near half, or null
      heatOn = from ? 1 : 0;
      if (from) { heatMap.dispose(); heatMap.image = from; heatMap.needsUpdate = true; }
    },
    dots(rows) {  // [x, z, colour]
      spots = rows.slice(0, 400);
      spotsAt = performance.now();
      dots.count = spots.length;
      spots.forEach(([, , color], i) => dots.setColorAt(i, colors[color]));
      if (dots.instanceColor) dots.instanceColor.needsUpdate = true;
    },
    // Plays the rallies one after the other. `names` are shown above the players, and `tell` is called
    // when each rally starts and ends. `yellow` is the team in yellow, 0 is the near one.
    play(rallies, { names = [], tell = () => {}, pace = 1, yellow = 0 } = {}) {
      quiet();
      this.dots([]);
      this.heat(null);
      list = rallies; told = tell; speed = pace;
      ball.visible = tail.visible = true;
      figures.forEach((f, i) => {
        const mine = (i < 2 ? 0 : 1) === yellow;
        f.body.visible = true;
        f.shirt.color.set(mine ? "#dcff3c" : "#ffffff");
        f.face.material.color.set(mine ? "#07142e" : "#dcff3c");
      });
      tags = names.map((name) => Object.assign(document.createElement("span"), { className: "tag", textContent: name }));
      box.append(...tags);
      start(0);
    },
    step: (by) => list.length && start(now + by),
    playing: (rallies) => list === rallies,
    quiet,
  };
}

