// hd v2: HD textures. tools/hd_upscale.py replaces the game's PNG/JPG art by upscaled copies and writes
// hd/hd.txt (line 1 = factor, then the upscaled files). This mod scales each of those images back down by
// 1/factor once it is loaded, so the layout is identical but the image has more pixels.
// v2 does NOT hook loadMovie / loadClip any more (that broke the real Flash player: black title screen).
// It scans the clip tree every few frames and compares each clip's _url with the list. The url already
// handled for a clip is remembered on its parent (loadMovie wipes the clip's own variables, not its scale).
_global.HD = { factor: 1, files: {}, n: 0, tick: 0, scanT: 0, fixed: 0, maxD: 12, visits: 0 };

HD.key = function (url) {
    var u = ("" + url).toLowerCase();
    var parts = u.split("\\").join("/").split("/");
    var n = parts.length;
    if (n < 2) { return u; }
    return parts[n - 2] + "/" + parts[n - 1];
};
HD.isHd = function (url) {
    if (url == undefined || url == "") { return false; }
    return HD.files[HD.key(url)] == 1;
};

HD.loadList = function () {
    var lv = new LoadVars();
    lv.onData = function (src) {
        if (src == undefined) { ModAPI.log("hd/hd.txt not found: HD off"); return; }
        var lines = src.split("\r").join("").split("\n");
        HD.factor = parseInt(lines[0]);
        if (isNaN(HD.factor) || HD.factor < 1) { HD.factor = 1; return; }
        var i = 1;
        while (i < lines.length) {
            var l = lines[i];
            if (l.length > 0) { HD.files[HD.key(l)] = 1; HD.n++; }
            i++;
        }
        ModAPI.log("HD: factor " + HD.factor + ", " + HD.n + " images");
    };
    lv.load("hd/hd.txt");
};

HD.fix = function (c, p, k) {
    var u = c._url;
    var mk = "hd_" + k;
    var mark = p[mk];
    if (mark == u) { c.hdOk = u; return; }
    var t = c.getBytesTotal();
    if (t <= 0) { return; }
    if (c.getBytesLoaded() < t) { return; }
    var now = HD.isHd(u);
    var was = HD.isHd(mark);
    if (now && !was) {
        if (c._width <= 0) { return; }
        c._xscale = c._xscale / HD.factor;
        c._yscale = c._yscale / HD.factor;
        HD.fixed++;
    }
    if (was && !now) {
        c._xscale = c._xscale * HD.factor;
        c._yscale = c._yscale * HD.factor;
    }
    p[mk] = u;
    c.hdOk = u;
};

// light scan: the clip tree is walked a little each frame (HD.budget clips), never all at once.
// Clips that hold an image or are still loading go to a watch list checked every frame (cheap), so an
// image is resized the frame it finishes loading.
HD.stack = [];
HD.watch = [];
HD.budget = 80;
HD.isImg = function (u) {
    var l = ("" + u).toLowerCase();
    var e = l.substr(l.length - 4);
    return e == ".png" || e == ".jpg" || e == "jpeg";
};
HD.see = function (c) {
    var p = c._parent;
    var wk = "hdw_" + c._name;
    if (p[wk]) { return; }
    var t = c.getBytesTotal();
    if (HD.isImg(c._url) || (t > 0 && c.getBytesLoaded() < t)) {
        p[wk] = true;
        HD.watch.push(c);
        HD.fix(c, p, c._name);
    }
};
HD.step = function () {
    if (HD.stack.length == 0) { HD.stack.push(_level0); }
    var n = 0;
    while (n < HD.budget && HD.stack.length > 0) {
        var mc = HD.stack.pop();
        n++;
        if (typeof mc == "movieclip") {
            if (!HD.isImg(mc._url)) {
                for (var k in mc) {
                    var c = mc[k];
                    if (typeof c == "movieclip") {
                        if (c._parent == mc && c._name == k) {
                            HD.visits++;
                            HD.see(c);
                            HD.stack.push(c);
                        }
                    }
                }
            }
        }
    }
};
HD.check = function () {
    var i = HD.watch.length - 1;
    while (i >= 0) {
        var c = HD.watch[i];
        var p = c._parent;
        if (typeof c != "movieclip" || p == undefined) { HD.watch.splice(i, 1); }
        else if (c.hdOk == c._url) { }
        else {
            HD.fix(c, p, c._name);
            var t = c.getBytesTotal();
            if (!HD.isImg(c._url) && (t <= 0 || c.getBytesLoaded() >= t)) {
                p["hdw_" + c._name] = false;
                HD.watch.splice(i, 1);
            }
        }
        i--;
    }
};

ModAPI.on("frame", function () {
    if (HD.factor > 1 && HD.n > 0) {
        HD.check();
        HD.step();
    }
    HD.tick++;
    if (HD.tick > 90) {
        HD.tick = 0;
        if (ModAPI.gfx.forced && _quality != ModAPI.gfx.quality) { _quality = ModAPI.gfx.quality; }
    }
});
HD.loadList();
ModAPI.register({ name: "hd", version: "2.1" });
