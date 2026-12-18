/* Kapitel des Tutorials (tutorial-kapitel.json, von docs/video/tutorial.py geschrieben): Sprungmarken unter dem Video,
   das laufende Kapitel wird hervorgehoben. Links wie …/#tutorial-5 springen direkt zu Kapitel 5. */
(async () => {
  const video = document.getElementById("tutorial-video");
  const liste = document.getElementById("kapitel");
  const zeit = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  let kapitel = [];
  try {
    kapitel = await (await fetch("tutorial-kapitel.json")).json();
  } catch (e) {
    return;   // ohne Kapitel bleibt das Video trotzdem abspielbar
  }
  kapitel.forEach((k, i) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.i = i;
    const z = document.createElement("span"); z.className = "zeit"; z.textContent = zeit(k.start);
    const t = document.createElement("span"); t.textContent = `${i + 1}. ${k.titel}`;
    b.append(z, t);
    b.addEventListener("click", () => springe(i));
    li.append(b);
    liste.append(li);
  });
  function springe(i) {
    video.currentTime = kapitel[i].start;
    video.play().catch(() => {});
    history.replaceState(null, "", `#tutorial-${i + 1}`);
  }
  const knoepfe = [...liste.querySelectorAll("button")];
  video.addEventListener("timeupdate", () => {
    let jetzt = -1;
    kapitel.forEach((k, i) => { if (video.currentTime + 0.3 >= k.start) jetzt = i; });
    knoepfe.forEach((b, i) => b.classList.toggle("jetzt", i === jetzt));
  });
  video.addEventListener("loadedmetadata", () => {
    document.getElementById("tutorial-dauer").textContent = `· ${Math.round(video.duration / 60)} Minuten`;
  });
  const m = location.hash.match(/^#tutorial-(\d+)$/);
  if (m && kapitel[m[1] - 1]) {
    document.getElementById("tutorial").scrollIntoView();
    video.addEventListener("loadedmetadata", () => { video.currentTime = kapitel[m[1] - 1].start; }, { once: true });
  }
})();
