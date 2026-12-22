// Example mod: shows how to react to game events. Copy it to mods/ and rebuild.
var label = ModAPI.text(ModAPI.top, "hello_txt", 8, 570, 400, 20, "hello_events actif", 12, 0x00FF88);
var n = 0;
ModAPI.on("balance", function (amount, currency) {
    label.text = "balance -> " + amount + " (" + currency + ")";
});
ModAPI.on("key", function (code) {
    if (code == 119 + 2) {            // F10: bonus de 500
        ModAPI.addMoney(500);
    }
});
ModAPI.on("frame", function () { n++; });   // appelé à chaque image
ModAPI.register({ name: "hello_events", version: "1.0" });
