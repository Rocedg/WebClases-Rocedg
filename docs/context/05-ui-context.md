# UI Context

## Current Direction

The UI should feel like a clear academic study platform: modern, calm, readable, and confidence-building.

It should guide the student toward useful actions:

- Start with notes.
- Practice exercises.
- Review exams.
- Consult PAU/selectividad information.

The site should not feel flashy, noisy, or overly experimental.

## Visual Principles

- Prioritize readability.
- Use clear hierarchy.
- Make cards and sections easy to scan.
- Use consistent buttons.
- Keep spacing comfortable.
- Keep page structure predictable.
- Use friendly academic language.
- Help the student know what to do next.

## Existing CSS System

Respect the current CSS split:

- `tokens.css`
- `layout.css`
- `components.css`
- `pages.css`
- `responsive.css`
- `style.css`

Use `tokens.css` for design variables. Extend existing component classes before inventing new one-off styles.

## Existing Visual Identity

Redesign approved by Edgar on 2026-12-27. It should look like study material,
not like a generic dashboard:

- White page with a squared-paper header (`.page-hero`) and ink blue for titles
  and main buttons.
- Lexend for titles, Figtree for text, Kalam only inside the pen drawings.
- One colour per block of topics (`TOPIC_TONES` in
  `services/exercise_taxonomy.py`, `.tone-*` in `tokens.css`) and one line icon
  per topic (`templates/components/_icons.html`).
- Yellow marks only the selected menu entry. Keep it pale.
- The bank, the notes and the exams show one course at a time.
- Exercises from a real exam show year, sitting and series on pink with normal
  text (`pau_tag`). No red text on red.
- Answer boxes are empty. How to write the answer goes behind the (i) of each
  written answer (`response_help()`) and floats while the mouse is on it (tap on a
  phone); multiple choice has none.
- Every colour is a variable of `tokens.css`; do not write colours in other files.
- Dark mode: the block `[data-bs-theme="dark"]` of `tokens.css` gives the same
  variables other, muted values. `static/js/theme.js` applies it before the page is
  drawn. The student chooses light, dark or like the device in `/settings`; light is
  the default and the choice stays in the browser. Check every new page in both.
  Figures of the exercises keep their light background and printing is always light.
- Catalan and English are automatic Google translations (`static/js/translate.js`),
  chosen in `/settings`. In Spanish nothing is requested from Google. Put the class
  `notranslate` on names, units and anything that must stay as written.

Do not invent a completely new visual identity unless the user explicitly asks for a redesign spec.

## Future UI Changes

Future UI changes should:

- Extend existing cards, panels, badges, and buttons.
- Reuse macros where possible.
- Preserve mobile readability.
- Avoid unnecessary JavaScript.
- Avoid adding frontend frameworks.
- Keep Bootstrap usage compatible with the existing templates.

## UI Validation

For UI changes, check:

- Desktop layout.
- Mobile layout.
- Navigation clarity.
- Button consistency.
- PDF links.
- Login/protected route flow.
- No broken template rendering.

