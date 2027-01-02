/*
 * Reusable free-recall drill: type an answer, get it checked instantly.
 *
 * Markup:
 *   <div class="drill">
 *     <div class="item" data-accept="ep.poll(1.0)||ep.poll(timeout=1.0)">
 *       <p>Prompt…</p>
 *     </div>
 *     ...
 *   </div>
 *
 * data-hint (optional): replaces the default advice after a wrong answer.
 * data-accept: accepted answers separated by "||". Before comparing, both sides
 * are normalised: whitespace and any "select." prefix are removed and quotes are
 * unified, so `ep.register(fd, select.EPOLLIN)` == `ep.register(fd,EPOLLIN)`.
 * Bitmask answers ("A | B") also match in any order.
 */
(function () {
  function norm(s) {
    return s.replace(/\s+/g, "").replace(/select\./g, "").replace(/'/g, '"');
  }
  // Sort the operands of "|" inside each argument list so A|B == B|A.
  function canon(s) {
    return norm(s).replace(/[A-Za-z_][\w.]*(?:\|[A-Za-z_][\w.]*)+/g,
      (m) => m.split("|").sort().join("|"));
  }

  document.querySelectorAll(".drill .item").forEach((item) => {
    const accepted = item.dataset.accept.split("||").map(canon);
    const model = item.dataset.accept.split("||")[0];

    const row = document.createElement("div");
    row.className = "drill-row";
    row.innerHTML =
      '<input type="text" spellcheck="false" autocomplete="off" aria-label="Your answer">' +
      '<button type="button" class="check">Check</button>' +
      '<button type="button" class="show">Show</button>';
    const fb = document.createElement("div");
    fb.className = "feedback";
    fb.setAttribute("aria-live", "polite");
    item.append(row, fb);

    const input = row.querySelector("input");
    const check = () => {
      const ok = accepted.includes(canon(input.value));
      fb.className = "feedback " + (ok ? "right" : "wrong");
      fb.textContent = ok ? "Correct." : "Not yet. " + (item.dataset.hint || "Check the call name, the arguments and the mask, then try again.");
    };
    row.querySelector(".check").addEventListener("click", check);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") check(); });
    row.querySelector(".show").addEventListener("click", () => {
      fb.className = "feedback";
      fb.innerHTML = "Model answer: <code></code>";
      fb.querySelector("code").textContent = model;
    });
  });
})();
