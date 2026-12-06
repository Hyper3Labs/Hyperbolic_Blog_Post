const figure = document.querySelector(".disk-figure");

if (figure) {
  const form = figure.querySelector("form");
  const radius = form.elements.radius;
  const angle = form.elements.angle;
  const line = figure.querySelector(".disk-geodesic");
  const point = figure.querySelector(".disk-marker");
  const visualCenter = 150;
  const visualRadius = 127;

  function update() {
    const r = Number(radius.value);
    const theta = Number(angle.value);
    const radians = theta * Math.PI / 180;
    const x = visualCenter + visualRadius * r * Math.cos(radians);
    const y = visualCenter - visualRadius * r * Math.sin(radians);

    line.setAttribute("x2", x);
    line.setAttribute("y2", y);
    point.setAttribute("cx", x);
    point.setAttribute("cy", y);

    form.elements["radius-value"].value = r.toFixed(2);
    form.elements["angle-value"].value = theta + "°";
    form.elements["euclidean-value"].value = r.toFixed(3);
    form.elements["hyperbolic-value"].value = (2 * Math.atanh(r)).toFixed(3);
  }

  form.addEventListener("input", update);
  form.addEventListener("reset", () => requestAnimationFrame(update));
  update();
}
