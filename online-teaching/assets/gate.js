(function () {
  var HASH = "152a8baa4d14950f3dbd8c9fe3046988a5f63e1e66cc72aa42f1f1adc91fdb58";
  var KEY = "ot-gate";
  try { if (localStorage.getItem(KEY) === HASH) return; } catch (e) {}

  var hide = document.createElement("style");
  hide.id = "gate-hide";
  hide.textContent = "body{visibility:hidden}";
  document.head.appendChild(hide);

  function sha256(s) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)).then(function (b) {
      return Array.prototype.map.call(new Uint8Array(b), function (x) {
        return ("0" + x.toString(16)).slice(-2);
      }).join("");
    });
  }

  function build() {
    document.body.innerHTML =
      '<main style="max-width:26rem;margin:18vh auto 0;padding:0 16px;font-family:\'IBM Plex Sans\',system-ui,sans-serif;visibility:visible">' +
      '<h1 style="font-size:1.4rem;margin:0 0 .5rem">Online teaching portfolio</h1>' +
      '<p style="margin:0 0 1rem">This portfolio is private for now. Enter the password to continue. If you were sent the link without one, write to <a href=\"mailto:justalewis1@gmail.com\">justalewis1@gmail.com</a>.</p>' +
      '<form id="gate-form"><label for="gate-pw" style="display:block;margin-bottom:.25rem">Password</label>' +
      '<input id="gate-pw" type="password" autocomplete="off" style="width:100%;padding:.5rem;font:inherit;box-sizing:border-box">' +
      '<button type="submit" style="margin-top:.75rem;padding:.5rem 1rem;font:inherit;cursor:pointer">Enter</button>' +
      '<p id="gate-msg" role="alert" style="color:#b00020;margin:.75rem 0 0"></p></form></main>';
    document.body.style.visibility = "visible";
    var f = document.getElementById("gate-form");
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      sha256(document.getElementById("gate-pw").value).then(function (h) {
        if (h === HASH) {
          try { localStorage.setItem(KEY, HASH); } catch (e) {}
          location.reload();
        } else {
          document.getElementById("gate-msg").textContent = "That password didn't work. Check for a typo and try again.";
        }
      });
    });
    document.getElementById("gate-pw").focus();
  }

  if (!window.crypto || !crypto.subtle) { document.addEventListener("DOMContentLoaded", function () { document.body.innerHTML = "<p style='padding:2rem'>This page needs a secure connection. Open the link with https:// at the start.</p>"; document.body.style.visibility = "visible"; }); return; }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build); else build();
})();
