# Contributing

## From draft to publication

1. Create a topic branch from the current default branch.
2. Run a scaffolding command from the README, or edit an existing QMD page. Keep new work as a draft while writing.
3. Preview locally and check both themes. Use a narrow viewport and the keyboard for any new control or figure. Restart the snapshot preview after editing source files.
4. Run the content validator, production build and affected automated tests.
5. Open a pull request. Include links to supporting research, reproduction notes, and figure attribution.
6. Ask an organizational reviewer to approve the work. Once the content and dates are ready, set the post's draft flag to false. For a series, set its status to published and add approved contributor IDs.
7. Merge after required checks and review pass. The default-branch workflow publishes the static artifact once Pages is configured.

## Editorial review

- Re-derive mathematical claims and confirm curvature conventions, variable definitions, units, and example values.
- Verify research claims against primary sources. Link the bibliography to stable DOI, arXiv or proceedings URLs where available.
- For each third-party figure, record creator, original source URL, license or specific permission, modifications and caption. Provide alt text that conveys the figure’s purpose. If rights are unclear, link to the source or use a reviewed original figure.
- Use meaningful headings, descriptive links, readable table headers and a text equivalent for visual signals. Verify contrast and keyboard operation in both themes.
- Check authors, affiliations, dates, categories, reading time and status. Confirm draft exclusion through the production build.
- Document the environment and expected output for code. Reproduce notebook or experiment outputs outside the publishing build.
- Read the final render for clarity. Verify preferred terms, correct citations and stable links.

## Repository settings

Maintainers can require pull requests, one organizational reviewer, the validation status check, and completed review conversations before merge. Protect the GitHub Pages environment and restrict deployment to the default branch.
