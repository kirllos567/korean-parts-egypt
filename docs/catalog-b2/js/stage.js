/*
 * stage.js — the 3D brake assembly in the hero (B2).
 * Plain WebGL, no library. Every part is built here from simple shapes (rings, cylinders, boxes).
 *
 *   Drag it      -> the disc spins, and glows hot when it is fast
 *   Point at it  -> that part grows, comes forward and shows its name; the others fade (on a phone: tap a part)
 *   Scroll down  -> the parts move further apart
 *
 * If the browser has no WebGL the area simply stays empty and the page works as usual.
 */
(function () {
    var stage = document.getElementById("stage");
    var canvas = stage && stage.querySelector("canvas");
    var gl = canvas && canvas.getContext("webgl", { antialias: true, alpha: true, premultipliedAlpha: true });
    if (!gl) { if (stage) stage.classList.add("no-3d"); return; }
    var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var TAU = Math.PI * 2;

    // ---------- 1. Shapes. The wheel's axle is the z axis. ----------
    function Mesh() { this.v = []; this.i = []; }
    Mesh.prototype.point = function (x, y, z, nx, ny, nz) { this.v.push(x, y, z, nx, ny, nz); return this.v.length / 6 - 1; };
    // Turn an outline [[radius, z], ...] around the axle. (cx, cy) moves it; a0..a1 makes only part of the turn.
    Mesh.prototype.turn = function (outline, seg, o) {
        o = o || {};
        var a0 = o.a0 || 0, a1 = o.a1 === undefined ? TAU : o.a1, cx = o.cx || 0, cy = o.cy || 0, m = this;
        for (var k = 0; k < outline.length; k++) {
            var p = outline[k], q = outline[(k + 1) % outline.length];
            var dr = q[0] - p[0], dz = q[1] - p[1], len = Math.hypot(dr, dz) || 1, nr = dz / len, nz = -dr / len, first = m.v.length / 6;
            for (var s = 0; s <= seg; s++) {
                var a = a0 + (a1 - a0) * s / seg, c = Math.cos(a), d = Math.sin(a), n = a, f = o.flat;
                if (f) n = a0 + (a1 - a0) * (Math.floor(s) + 0.5) / seg;
                if (f && s < seg) {                       // flat sides (hexagon nuts)
                    var b = a0 + (a1 - a0) * (s + 1) / seg, cn = Math.cos(n) * nr, sn = Math.sin(n) * nr;
                    var i0 = m.point(cx + p[0] * c, cy + p[0] * d, p[1], cn, sn, nz), i1 = m.point(cx + q[0] * c, cy + q[0] * d, q[1], cn, sn, nz);
                    var i2 = m.point(cx + p[0] * Math.cos(b), cy + p[0] * Math.sin(b), p[1], cn, sn, nz), i3 = m.point(cx + q[0] * Math.cos(b), cy + q[0] * Math.sin(b), q[1], cn, sn, nz);
                    m.i.push(i0, i2, i1, i1, i2, i3);
                } else if (!f) {
                    m.point(cx + p[0] * c, cy + p[0] * d, p[1], c * nr, d * nr, nz);
                    m.point(cx + q[0] * c, cy + q[0] * d, q[1], c * nr, d * nr, nz);
                    if (s < seg) { var e = first + s * 2; m.i.push(e, e + 2, e + 1, e + 1, e + 2, e + 3); }
                }
            }
        }
        if (o.a1 !== undefined) [a0, a1].forEach(function (a, side) {      // close the two cut ends
            var c = Math.cos(a), d = Math.sin(a), sg = side ? 1 : -1, base = m.v.length / 6;
            outline.forEach(function (p) { m.point(p[0] * c, p[0] * d, p[1], -d * sg, c * sg, 0); });
            for (var k = 1; k < outline.length - 1; k++) m.i.push(base, base + k, base + k + 1);
        });
        return m;
    };
    // Outline of a ring with softened edges (b), so the edges catch the light.
    function ring(r0, r1, z0, z1, b) {
        return [[r1 - b, z0], [r1, z0 + b], [r1, z1 - b], [r1 - b, z1], [r0 + b, z1], [r0, z1 - b], [r0, z0 + b], [r0 + b, z0]];
    }
    function rod(r, z0, z1, b) { return ring(0, r, z0, z1, b).slice(0, 4).concat([[0, z1], [0, z0]]); }
    Mesh.prototype.ball = function (cx, cy, cz, r) {
        var first = this.v.length / 6, A = 16, B = 10;
        for (var j = 0; j <= B; j++) for (var k = 0; k <= A; k++) {
            var t = Math.PI * j / B, a = TAU * k / A, x = Math.sin(t) * Math.cos(a), y = Math.sin(t) * Math.sin(a), z = Math.cos(t);
            this.point(cx + x * r, cy + y * r, cz + z * r, x, y, z);
            if (j < B && k < A) { var e = first + j * (A + 1) + k; this.i.push(e, e + 1, e + A + 1, e + 1, e + A + 2, e + A + 1); }
        }
        return this;
    };
    function around(n, r, fn) { for (var k = 0; k < n; k++) { var a = TAU * k / n; fn(Math.cos(a) * r, Math.sin(a) * r, a); } }

    // ---------- 2. The parts ----------
    // mat: 0 steel, 1 brake disc, 2 dark casting, 3 paint, 4 mirror, 5 brake lining. slide: how far it moves along the axle when the parts open.
    var parts = [];
    // group: pieces that light up and grow together. at: the point a piece grows from.
    var GROUPS = [{ name: "disc", grow: 0.13 }, { name: "hub", grow: 0.4 }, { name: "nut", grow: 0.75 }, { name: "bearing", grow: 0.42 }, { name: "pads", grow: 0.28 }];
    GROUPS.forEach(function (g) { g.on = 0; });
    function part(group, at, mat, slide, spins, build, out) { var m = new Mesh(); build(m); parts.push({ group: group, at: at, mesh: m, mat: mat, slide: slide, spins: spins, out: out || 0 }); }
    var PAD = [Math.cos(1.17) * 0.81, Math.sin(1.17) * 0.81];

    part(0, [0, 0, 0], 1, 0.12, true, function (m) {
        m.turn(ring(0.55, 1, 0.032, 0.075, 0.008), 120).turn(ring(0.55, 1, -0.075, -0.032, 0.008), 120);
        for (var k = 0; k < 40; k++) { var a = TAU * k / 40; m.turn(ring(0.57, 0.975, -0.034, 0.034, 0.002), 1, { a0: a, a1: a + 0.035 }); }
        for (var h = 0; h < 3; h++) for (k = 0; k < 14; k++) {      // inside walls of the drilled holes
            var b = TAU * k / 14 + h * 0.16, r = 0.67 + h * 0.115, hx = Math.cos(b) * r, hy = Math.sin(b) * r;
            [[0.034, 0.073], [-0.073, -0.034]].forEach(function (z) { m.turn([[0.0225, z[1]], [0.0225, z[0]]], 12, { cx: hx, cy: hy }); });
        }
    });
    part(0, [0, 0, 0], 2, 0.12, true, function (m) {      // the disc's hat
        m.turn([[0.56, -0.03], [0.56, 0.03], [0.5, 0.05], [0.49, 0.2], [0.465, 0.225], [0.18, 0.225], [0.17, 0.215], [0.17, 0.18], [0.44, 0.18], [0.45, -0.03]], 96);
    });
    part(1, [0, 0, 0.1], 0, -0.5, true, function (m) {      // hub: flange, nose, axle tube, studs
        m.turn(ring(0.1, 0.43, 0.1, 0.17, 0.014), 80).turn(ring(0.1, 0.16, 0.16, 0.34, 0.012), 48).turn(ring(0.1, 0.2, -0.42, 0.11, 0.014), 56);
        around(5, 0.33, function (x, y) { m.turn(rod(0.03, 0.16, 0.46, 0.01), 20, { cx: x, cy: y }); });
    });
    around(5, 0.33, function (x, y) {       // wheel nuts, each one its own piece
        part(2, [x, y, 0.29], 4, 0.95, true, function (m) { m.turn(ring(0.032, 0.072, 0.24, 0.35, 0.014), 6, { cx: x, cy: y, flat: true }).turn(ring(0.03, 0.088, 0.225, 0.245, 0.006), 28, { cx: x, cy: y }); });
    });
    part(3, [0, 0, -0.23], 0, -1.15, false, function (m) { m.turn(ring(0.37, 0.45, -0.34, -0.12, 0.014), 80); });
    part(3, [0, 0, -0.23], 4, -1.15, true, function (m) { m.turn(ring(0.2, 0.265, -0.34, -0.12, 0.012), 64); around(13, 0.318, function (x, y) { m.ball(x, y, -0.23, 0.058); }); });
    // Brake pads, one on each side of the disc: gray lining in two blocks, on a painted steel plate with two ears.
    function pad(side, slide, out) {
        var at = [PAD[0], PAD[1], side * 0.15];
        function flat(r0, r1, z0, z1, b) { return side > 0 ? ring(r0, r1, z0, z1, b) : ring(r0, r1, -z1, -z0, b); }
        part(4, at, 5, slide, false, function (m) {
            m.turn(flat(0.63, 0.99, 0.08, 0.175, 0.014), 18, { a0: 0.73, a1: 1.145 }).turn(flat(0.63, 0.99, 0.08, 0.175, 0.014), 18, { a0: 1.195, a1: 1.61 });
        }, out);
        part(4, at, 3, slide, false, function (m) {
            m.turn(flat(0.6, 1.02, 0.172, 0.215, 0.01), 40, { a0: 0.68, a1: 1.66 }).turn(flat(0.72, 0.86, 0.172, 0.215, 0.01), 6, { a0: 0.56, a1: 0.7 }).turn(flat(0.72, 0.86, 0.172, 0.215, 0.01), 6, { a0: 1.64, a1: 1.78 });
        }, out);
        part(4, at, 4, slide, false, function (m) {      // two rivets
            [0.94, 1.4].forEach(function (t) { m.turn(side > 0 ? rod(0.035, 0.21, 0.228, 0.008) : ring(0, 0.035, -0.228, -0.21, 0.008), 24, { cx: Math.cos(t) * 0.81, cy: Math.sin(t) * 0.81 }); });
        }, out);
    }
    pad(1, 0.62, 0.2); pad(-1, -0.5, 0.36);

    // ---------- 3. Light and metal (runs on the graphics chip) ----------
    var VS = "attribute vec3 p,n;uniform mat4 M,P;varying vec3 o,w,N,X;uniform mat3 R;void main(){vec4 q=M*vec4(p,1.);o=p;w=q.xyz;N=R*n;X=R*vec3(0,0,1);gl_Position=P*q;}";
    var FS = "precision highp float;varying vec3 o,w,N,X;uniform float mat,heat,on,dim,pick;uniform mat3 R;" +
        // The studio around the part: neutral gray room, one big soft light above, two strips, a floor that turns warm when the disc is hot.
        "vec3 room(vec3 d,float s){vec3 c=mix(vec3(.05,.052,.057),vec3(.4,.41,.43),smoothstep(-1.,1.,d.y));" +
        "c+=vec3(.92,.97,1.)*1.9*smoothstep(.62-s,.80+s,dot(d,normalize(vec3(-.45,.75,.5))));" +
        "c+=vec3(.95,.97,1.)*1.4*smoothstep(.16+s,.0,abs(d.x-.78))*smoothstep(-.7,.3,d.y);" +
        "c+=vec3(.9,.93,1.)*.8*smoothstep(.12+s,.0,abs(d.x+.86));" +
        "c+=(vec3(.3)+vec3(1.,.36,.1)*heat*.8)*smoothstep(.25,1.,-d.y);return c;}" +
        "void main(){float r=length(o.xy),a=atan(o.y,o.x);" +
        "if(mat==1.){for(int i=0;i<3;i++){float f=float(i),q=.67+f*.115,g=6.2831853/14.,b=mod(a-f*.16+g*.5+12.566,g)-g*.5;if(length(vec2(r-q,b*q))<.0222&&abs(o.z)>.03&&N!=vec3(0.)&&abs(dot(normalize(N),normalize(X)))>.5)discard;}}" +
        "if(mat==2.&&o.z>.17){float g=6.2831853/5.,b=mod(a+g*.5+12.566,g)-g*.5;if(length(vec2(r-.33,b*.33))<.043)discard;}" +
        "if(pick>0.){gl_FragColor=vec4(pick/255.,0.,0.,1.);return;}" +
        "vec3 v=normalize(vec3(0.,0.,6.)-w),m=normalize(N);if(dot(m,v)<0.)m=-m;vec3 k=reflect(-v,m);float fr=pow(1.-max(dot(m,v),0.),5.);vec3 c;" +
        "if(mat==1.){vec3 rad=normalize(R*vec3(o.xy/r,0.)),t=normalize(cross(X,rad));float face=smoothstep(.7,.95,abs(dot(m,normalize(X))));" +
        "float line=.86+.14*sin(r*420.)*sin(r*97.);c=room(k,.22)*vec3(.55,.58,.64);" +
        "vec3 h1=normalize(v+normalize(vec3(-.45,.75,.5))),h2=normalize(v+normalize(vec3(.9,.15,.45)));" +
        "float s1=pow(sqrt(max(0.,1.-dot(t,h1)*dot(t,h1))),70.),s2=pow(sqrt(max(0.,1.-dot(t,h2)*dot(t,h2))),50.);" +
        "c=mix(c,(vec3(.3,.31,.33)+vec3(.95,.97,1.)*s1*1.2+vec3(.85,.9,1.)*s2*.7)*line,face);" +
        "float z=smoothstep(.56,.72,r)*smoothstep(1.02,.86,r),e=heat*(.35+.65*z);c+=vec3(1.,.22,.03)*e*1.5+vec3(1.,.62,.2)*e*e*1.3;}" +
        "else if(mat==2.)c=room(k,.45)*vec3(.36,.37,.4)+vec3(.02)+vec3(1.,.2,.03)*heat*.22*smoothstep(.3,.56,r);" +
        "else if(mat==3.){float d=max(dot(m,normalize(vec3(-.45,.75,.5))),0.),d2=max(dot(m,normalize(vec3(.9,.15,.45))),0.);c=vec3(.0,.44,.29)*(.24+1.25*d+.5*d2)+room(k,.06)*(.05+.5*fr);}" +
        "else if(mat==5.){float d=max(dot(m,normalize(vec3(-.45,.75,.5))),0.),q=fract(sin(dot(floor(o*90.),vec3(12.99,78.23,37.72)))*43758.5);c=vec3(.2,.21,.25)*(.35+1.1*d)*(.72+.56*q);c+=step(.965,q)*vec3(.35,.3,.24)*(.3+d);}" +
        "else if(mat==4.)c=room(k,.03)*vec3(.95,.97,1.);" +
        "else c=room(k,.12)*vec3(.66,.7,.78);" +
        "c+=vec3(.5)*fr*.3;c*=(1.+.3*on);c+=vec3(.6)*pow(1.-max(dot(m,v),0.),2.5)*on*.5;c=1.-exp(-c*1.35);c=mix(c,vec3(dot(c,vec3(.33))*.25+.68),dim*.8);gl_FragColor=vec4(c,1.);}";
    function shader(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s)); return s; }
    var prog, loc;
    function setup() {
        prog = gl.createProgram();
        gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
        gl.bindAttribLocation(prog, 0, "p"); gl.bindAttribLocation(prog, 1, "n"); gl.linkProgram(prog); gl.useProgram(prog);
        loc = {}; ["M", "P", "R", "mat", "heat", "on", "dim", "pick"].forEach(function (u) { loc[u] = gl.getUniformLocation(prog, u); });
        parts.forEach(function (p) {
            p.vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, p.vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(p.mesh.v), gl.STATIC_DRAW);
            p.ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, p.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(p.mesh.i), gl.STATIC_DRAW);
            p.count = p.mesh.i.length;
        });
        gl.enableVertexAttribArray(0); gl.enableVertexAttribArray(1); gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);
    }

    // ---------- 4. Movement ----------
    var angle = 0.4, speed = still ? 0 : 6, heat = 0, open = still ? 0.8 : 0, tiltX = 0, tiltY = 0, aimX = 0, aimY = 0, last = 0, born = 0, seen = true, running = false;

    // ---- The part under the mouse (or finger) ----
    var mouse = null, chosen = -1, tag = document.getElementById("stageTag"), tapTimer = 0;
    var lost = 0;
    function choose(n) {
        if (n < 0 && mouse && chosen >= 0) { if (!lost) lost = performance.now(); if (performance.now() - lost < 260) return; }   // no flicker between two parts
        lost = 0;
        if (n !== chosen) {
            chosen = n;
            if (tag) { tag.hidden = n < 0; if (n >= 0) tag.textContent = window.t ? window.t("part." + GROUPS[n].name) : ""; }
        }
        if (n >= 0 && tag) {
            var half = tag.offsetWidth / 2 + 8, x = Math.max(half, Math.min(canvas.clientWidth - half, mouse.x));
            tag.style.transform = "translate(" + (x - half + 8) + "px," + Math.max(4, mouse.y - 74) + "px)";
        }
    }
    function follow(e) { var b = canvas.getBoundingClientRect(); mouse = { x: e.clientX - b.left, y: e.clientY - b.top }; run(); }

    function draw() {
        var dpr = Math.min(window.devicePixelRatio || 1, 2), W = Math.round(canvas.clientWidth * dpr), H = Math.round(canvas.clientHeight * dpr);
        if (!W || !H) return;
        if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
        gl.viewport(0, 0, W, H);
        var asp = W / H, f = 3.5 * Math.min(1, asp / 1.02), near = 1, far = 20;
        gl.uniformMatrix4fv(loc.P, false, [f / asp, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0]);
        var ya = -0.78 + tiltX * 0.28, xa = 0.3 + tiltY * 0.2, cy = Math.cos(ya), sy = Math.sin(ya), cx = Math.cos(xa), sx = Math.sin(xa);
        // columns of the view rotation: turn left/right, then up/down
        var A = [cy, sx * sy, -cx * sy], B = [0, cx, sx], C = [sy, -sx * cy, cx * cy];
        var spread = open + Math.min(0.5, Math.max(0, window.scrollY / 900)), any = 0;
        GROUPS.forEach(function (g) { any = Math.max(any, g.on); });
        gl.uniform1f(loc.heat, heat);
        function all(picking) {
            gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
            // (while finding the part, the small nuts count as bigger, so they are easy to hit)
            parts.forEach(function (p) {
                var g = GROUPS[p.group], size = (1 + g.grow * g.on) * (picking && p.group === 2 ? 2.2 : 1), t = p.spins ? angle : 0, c = Math.cos(t), s = Math.sin(t), Rm = [], S, T, k;
                // The pads make room when the disc grows. A chosen part also comes a little toward the viewer.
                var z = p.slide * spread, u = p.out * spread + (p.group === 4 ? GROUPS[0].on * 0.16 : 0), ox = u * Math.cos(1.17), oy = u * Math.sin(1.17);
                for (k = 0; k < 3; k++) Rm[k] = A[k] * c + B[k] * s;
                for (k = 0; k < 3; k++) Rm[3 + k] = -A[k] * s + B[k] * c;
                for (k = 0; k < 3; k++) Rm[6 + k] = C[k];
                T = [0, 1, 2].map(function (i) { return A[i] * ox + B[i] * oy + C[i] * z + (1 - size) * (Rm[i] * p.at[0] + Rm[3 + i] * p.at[1] + Rm[6 + i] * p.at[2]); });
                S = Rm.map(function (n) { return n * size; });
                gl.uniformMatrix3fv(loc.R, false, Rm);
                gl.uniformMatrix4fv(loc.M, false, [S[0], S[1], S[2], 0, S[3], S[4], S[5], 0, S[6], S[7], S[8], 0, T[0], T[1], T[2] - 6, 1]);
                gl.uniform1f(loc.mat, p.mat); gl.uniform1f(loc.on, g.on); gl.uniform1f(loc.dim, any * (1 - g.on)); gl.uniform1f(loc.pick, picking ? p.group + 1 : 0);
                gl.bindBuffer(gl.ARRAY_BUFFER, p.vb); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
                gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, p.ib); gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_SHORT, 0);
            });
        }
        if (mouse) {      // Which part is under the pointer? Draw one pixel with a number instead of a color, and read it.
            var px = Math.round(mouse.x * dpr), py = H - 1 - Math.round(mouse.y * dpr), got = new Uint8Array(4);
            gl.enable(gl.SCISSOR_TEST); gl.scissor(px, py, 1, 1); all(true); gl.readPixels(px, py, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, got); gl.disable(gl.SCISSOR_TEST);
            choose(got[3] > 200 && got[0] >= 1 && got[0] <= GROUPS.length ? got[0] - 1 : -1);
        } else choose(-1);
        all(false);
        stage.style.setProperty("--heat", heat.toFixed(3));
    }
    function frame(now) {
        if (!running) return;
        var dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now; if (!born) born = now;
        var idle = still ? 0 : chosen >= 0 ? 0.1 : 0.35;      // slows down while you look at a part
        speed += (idle - speed) * (1 - Math.exp(-dt * 1.1));
        angle += speed * dt;
        var want = Math.max(0, Math.min(1, (Math.abs(speed) - 6) / 8));      // hot only after a real spin
        heat += (want - heat) * (1 - Math.exp(-dt * (want > heat ? 5 : 0.75)));
        if (!still && now - born > 700) open += (0.8 - open) * (1 - Math.exp(-dt * 2.6));
        tiltX += (aimX - tiltX) * (1 - Math.exp(-dt * 5)); tiltY += (aimY - tiltY) * (1 - Math.exp(-dt * 5));
        var moving = false;
        GROUPS.forEach(function (g, i) {
            var to = i === chosen ? 1 : 0;
            if (still) g.on = to; else g.on += (to - g.on) * (1 - Math.exp(-dt * 9));
            if (Math.abs(to - g.on) > 0.01) moving = true;
        });
        var before = chosen;
        draw();
        if (still && !moving && before === chosen && Math.abs(speed) < 0.02 && heat < 0.12) { running = false; return; }
        requestAnimationFrame(frame);
    }
    function run() { if (!running && seen && !document.hidden) { running = true; last = performance.now(); requestAnimationFrame(frame); } }

    // Drag = spin
    var held = null;
    canvas.addEventListener("pointerdown", function (e) { clearTimeout(tapTimer); follow(e); held = e.clientX; canvas.setPointerCapture(e.pointerId); stage.classList.add("held"); });
    canvas.addEventListener("pointermove", function (e) {
        follow(e);
        if (held === null) return;
        speed = Math.max(-24, Math.min(24, speed + (e.clientX - held) * 0.07)); held = e.clientX; run();
    });
    ["pointerup", "pointercancel"].forEach(function (n) { canvas.addEventListener(n, function (e) {
        held = null; stage.classList.remove("held");
        if (e.pointerType !== "mouse") { clearTimeout(tapTimer); tapTimer = setTimeout(function () { mouse = null; run(); }, n === "pointerup" ? 2200 : 0); }
    }); });
    canvas.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") { mouse = null; run(); } });
    if (!still && window.matchMedia("(hover: hover)").matches) window.addEventListener("pointermove", function (e) { aimX = e.clientX / innerWidth * 2 - 1; aimY = e.clientY / innerHeight * 2 - 1; }, { passive: true });

    canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); running = false; });
    canvas.addEventListener("webglcontextrestored", function () { setup(); run(); });
    setup();
    // Only draw while it is on the screen (saves battery).
    if (window.IntersectionObserver) new IntersectionObserver(function (en) { seen = en[0].isIntersecting; if (seen) run(); else running = false; }).observe(stage);
    document.addEventListener("visibilitychange", function () { if (document.hidden) running = false; else run(); });
    window.addEventListener("resize", function () { if (!running) draw(); });
    if (still) draw(); else run();
})();
