const toc = document.querySelector("#TOC");
const header = document.querySelector("#quarto-document-content > #title-block-header");

if (toc && header && toc.querySelector("ul")) {
  const details = document.createElement("details");
  details.className = "mobile-toc";

  const summary = document.createElement("summary");
  summary.textContent = toc.querySelector("#toc-title")?.textContent || "On this page";

  const list = toc.querySelector("ul").cloneNode(true);
  for (const element of list.querySelectorAll("[id], [aria-current], .active")) {
    element.removeAttribute("id");
    element.removeAttribute("aria-current");
    element.classList.remove("active");
  }

  details.append(summary, list);
  header.after(details);
}

for (const category of document.querySelectorAll(".quarto-listing-category .category, .quarto-listing .listing-category")) {
  category.setAttribute("role", "button");
  category.tabIndex = 0;
  category.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      category.click();
    }
  });
}
