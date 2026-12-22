// Example of a mod with a server part: F7 sends a "shout" to the server plugin 41 (server/shout.py),
// which relays it to every player. Incoming shouts are shown on screen for 4 seconds.
var box = ModAPI.text(ModAPI.top, "shout_txt", 8, 540, 600, 24, "", 14, 0xFFDD33);
var left = 0;

ModAPI.net.on("41", "shout", function (node, bid) {
    box.text = node.attributes.n + ": " + node.attributes.t;
    left = 120;
});

ModAPI.on("frame", function () {
    if (left > 0) { left--; if (left == 0) { box.text = ""; } }
});

ModAPI.on("key", function (code) {
    if (code == 118) {                                   // F7
        if (!ModAPI.net.send("41", "<shout t=\"Hello from F7!\"/>", "0")) { ModAPI.log("not connected to a server"); }
    }
});

ModAPI.register({ name: "shout_mod", version: "1.0.0" });
