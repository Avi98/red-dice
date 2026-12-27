/*
 * Reusable multiple-choice quiz.
 *
 * Markup:
 *   <div class="quiz">
 *     <div class="q" data-answer="2">            <!-- 0-based index of the right option -->
 *       <p>Question text</p>
 *       <div class="opts">
 *         <button class="opt" data-why="Why this is wrong/right">Option A</button>
 *         ...
 *       </div>
 *     </div>
 *     <p class="score"></p>
 *   </div>
 *
 * First click on a question locks it in (retrieval counts only on the first try),
 * reveals the right option, and shows the clicked option's data-why.
 */
(function () {
  function setup(quiz) {
    const questions = Array.from(quiz.querySelectorAll(".q"));
    const scoreEl = quiz.querySelector(".score");
    let answered = 0;
    let correct = 0;

    function updateScore() {
      if (!scoreEl) return;
      scoreEl.textContent =
        answered === questions.length
          ? `Score: ${correct} / ${questions.length}. ` +
            (correct === questions.length
              ? "Come back in a few days and try again from memory."
              : "Reread the sections behind the ones you missed, then retry tomorrow.")
          : `${answered} / ${questions.length} answered`;
    }

    questions.forEach((q) => {
      const answer = Number(q.dataset.answer);
      const opts = Array.from(q.querySelectorAll("button.opt"));
      const fb = document.createElement("div");
      fb.className = "feedback";
      fb.setAttribute("aria-live", "polite");
      q.appendChild(fb);

      opts.forEach((btn, i) => {
        btn.type = "button";
        btn.addEventListener("click", () => {
          const isRight = i === answer;
          opts.forEach((b, j) => {
            b.disabled = true;
            if (j === answer) b.classList.add("right");
          });
          if (!isRight) btn.classList.add("wrong");
          fb.className = "feedback " + (isRight ? "right" : "wrong");
          fb.textContent = (isRight ? "Correct. " : "Not quite. ") + (btn.dataset.why || "");
          answered += 1;
          if (isRight) correct += 1;
          updateScore();
        });
      });
    });

    updateScore();
  }

  document.querySelectorAll(".quiz").forEach(setup);
})();
