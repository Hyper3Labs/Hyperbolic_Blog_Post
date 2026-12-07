import { AxeBuilder } from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const home = "/Hyperbolic_Blog_Post/";
const demo = home + "demos/poincare-ball/index.html";
const fixtureHome = "/series-fixture/";
const articleTitle = "Reference and equation fixture";
const article = fixtureHome + "articles/posts/reference-and-equation-fixture/index.html";
const fixture = fixtureHome + "series/navigation-fixture/";

async function setTheme(page, theme) {
  if (!(await page.locator("body").evaluate((body, name) => body.classList.contains("quarto-" + name), theme))) {
    await page.locator(".quarto-color-scheme-toggle").first().click();
  }
  await expect(page.locator("body")).toHaveClass(new RegExp("quarto-" + theme));
}

test("homepage functions under the Pages subpath", async ({ page, request }) => {
  await page.goto(home + "index.html");
  await expect(page.getByRole("heading", { name: "Understanding the geometry of intelligence" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Explore the Poincaré disk" })).toHaveAttribute("href", /demos\/poincare-ball\/index\.html$/);
  await expect(page.getByRole("heading", { name: "Latest publications" })).toBeVisible();
  await expect(page.locator(".hero-figure img")).toHaveJSProperty("complete", true);
  await expect(page.locator(".hero-figure img").evaluate((image) => image.naturalWidth)).resolves.toBeGreaterThan(0);
  await page.getByRole("link", { name: "Browse series" }).click();
  await expect(page.getByRole("heading", { name: "Educational series" })).toBeVisible();
  expect((await request.get(home + "search.json")).ok()).toBeTruthy();
  expect((await request.get(home + "templates/chapter.qmd")).status()).toBe(404);
  expect((await request.get(home + "404.html")).ok()).toBeTruthy();
  const feed = await request.get(home + "feed.xml");
  expect(await feed.text()).toContain("<rss");
  await page.goto(fixtureHome + "articles/index.html");
  const category = page.locator(".quarto-listing-category .category").filter({ hasText: /^Test category/ });
  await category.press("Enter");
  await expect(page.getByRole("link", { name: articleTitle })).toBeVisible();
});

test("global search opens a publication", async ({ page }) => {
  await page.goto(fixtureHome + "index.html");
  await page.locator("#quarto-search button").click();
  await page.locator("input.aa-Input").fill("Reference and equation");
  const result = page.locator(".aa-Item").filter({ hasText: articleTitle }).first();
  await expect(result).toBeVisible();
  await result.click();
  await expect(page).toHaveURL(/reference-and-equation-fixture/);
});

test("native mathematical references, bibliography and clipboard", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto(article);
  await expect(page.locator("#eq-fixture")).toBeVisible();
  await expect(page.locator("#eq-fixture mjx-container")).toBeVisible({ timeout: 20_000 });
  await expect(page.locator("a[href$='#eq-fixture']")).toBeVisible();
  await expect(page.locator("#ref-fixture-reference")).toContainText(/browser fixture reference/i);
  await expect(page.locator("#TOC a[href$='#python']")).toBeVisible();
  await page.locator(".code-copy-button").click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain("def square");
});

test("disk uses keyboard controls and analytic distances", async ({ page, request }) => {
  await page.goto(demo);
  const radius = page.getByLabel("Euclidean radius");
  const angle = page.getByRole("slider", { name: "Angle" });
  const hyperbolic = page.locator('output[name="hyperbolic-value"]');
  await expect(hyperbolic).toHaveText("1.153");
  await radius.focus();
  await expect(radius).toBeFocused();
  await radius.press("End");
  await expect(page.locator('output[name="euclidean-value"]')).toHaveText("0.990");
  await expect(hyperbolic).toHaveText("5.293");
  const marker = page.locator(".disk-marker");
  const previous = await marker.getAttribute("cx");
  await angle.press("Home");
  await expect(marker).not.toHaveAttribute("cx", previous);
  await expect(hyperbolic).toHaveText("5.293");
  await page.getByRole("button", { name: "Reset point" }).click();
  await expect(hyperbolic).toHaveText("1.153");
  await radius.press("Home");
  await expect(hyperbolic).toHaveText("0.000");
  const download = page.getByRole("link", { name: "Download the Plotly notebook" });
  expect((await request.get(new URL(await download.getAttribute("href"), page.url()).href)).ok()).toBeTruthy();
});

test("published chapters follow chapter order and skip drafts", async ({ page, request }) => {
  await page.goto(fixture + "index.html");
  await expect(page.locator(".chapter-list li")).toHaveCount(3);
  await expect(page.locator(".chapter-list li")).toHaveText([
    /Coordinate systems/, /Working with curvature/, /Comparing models/,
  ]);
  await page.locator(".chapter-list li").nth(1).getByRole("link").click();
  await expect(page.locator(".chapter-context")).toContainText("Chapter 4");
  await expect(page.locator(".nav-page-previous")).toContainText("Coordinate systems");
  await expect(page.locator(".nav-page-next")).toContainText("Comparing models");
  await expect(page.locator("#quarto-sidebar")).toContainText("4. Working with curvature");
  await expect(page.locator("#TOC")).toContainText("Fixture explanation");
  await expect(page.getByRole("link", { name: "Back to the series overview" })).toBeVisible();
  expect((await request.get(fixture + "chapters/02-unpublished-chapter/index.html")).status()).toBe(404);
});

for (const width of [375, 768, 1024, 1440, 1920]) {
  test("responsive layout at " + width + "px", async ({ page }, info) => {
    await page.setViewportSize({ width, height: 950 });
    for (const [name, url] of [["home", home + "index.html"], ["article", article], ["demo", demo]]) {
      await page.goto(url);
      await expect(page.locator("main")).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      if (width === 375 || width === 1440) {
        if (name === "article") await expect(page.locator("#eq-fixture mjx-container")).toBeVisible();
        await page.screenshot({ path: info.outputPath(name + "-dark.png"), fullPage: true });
        await setTheme(page, "light");
        if (name === "article") await expect(page.locator("#eq-fixture mjx-container")).toBeVisible();
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
        await page.screenshot({ path: info.outputPath(name + "-light.png"), fullPage: true });
        await setTheme(page, "dark");
      }
    }
    if (width === 375) {
      await page.goto(article);
      await page.locator(".mobile-toc summary").click();
      await expect(page.locator(".mobile-toc a[href$='#python']")).toBeVisible();
      await expect(page.locator("#eq-fixture mjx-container")).toBeVisible();
      await page.goto(home + "index.html");
      await page.locator("button.navbar-toggler").click();
      await expect(page.getByRole("link", { name: "Paper Reviews", exact: true })).toBeVisible();
      await page.goto(fixture + "chapters/04-working-with-curvature/index.html");
      const chapterNavigation = page.locator(".quarto-secondary-nav button");
      await expect(chapterNavigation).toBeVisible();
      await chapterNavigation.click();
      await expect(page.locator("#quarto-sidebar .sidebar-menu-container")).toBeVisible();
    }
  });
}

for (const theme of ["dark", "light"]) {
  test("WCAG AA automated checks in " + theme, async ({ page }) => {
    for (const url of [home + "index.html", home + "articles/index.html", demo, article]) {
      await page.goto(url);
      await setTheme(page, theme);
      const analysis = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      expect(analysis.violations.map(({ id, nodes }) => ({ id, nodes: nodes.map(({ target, failureSummary }) => ({ target, failureSummary })) }))).toEqual([]);
    }
  });
}
