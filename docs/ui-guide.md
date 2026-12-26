# UI guide

The page follows [Material Design 3](https://m3.material.io/). Sizes and states come from Google's
[published tokens](https://github.com/material-components/material-web/tree/main/tokens). The page is
plain HTML, CSS and JavaScript, so it does not load the Material library.

## Colour

- Use the roles at the top of `styles.css`, such as `--primary` and `--surface`. Never write a colour
  in a component or in another rule.
- Every role has a light and a dark value. Check both.
- Text needs a contrast of at least 4.5 to 1.
- Never show meaning by colour alone. A selected chip also has a check mark, and a risk cell has a
  number.

## Type

| Class | Size / line | Use |
| --- | --- | --- |
| `display` | 45 / 52 | The one main number |
| `headline-medium` | 28 / 36 | Company name, percentage done |
| `title-large` | 22 / 28 | Page sections and main cards |
| `title-medium` | 16 / 24, medium | Titles inside a section |
| `body-large` | 16 / 24 | Normal text |
| `body-medium` | 14 / 20 | Supporting text |
| `body-small` | 12 / 16 | Short remarks only |

## Spacing and layout

- Spacing is a multiple of 4px, and usually of 8px: 8 inside a group, 16 between parts of a card, 24
  between cards and inside them, 40 above a section.
- Two columns from 840px. Below that, one column. Below 600px, the edges are 16px instead of 24px.
- Nothing may scroll sideways from 320px up. A browser test checks this.

## Shape

Text fields 4px, chips 8px, cards 12px, upload icon 16px, buttons fully round.

## Buttons

| Kind | Use | Shape |
| --- | --- | --- |
| Filled | The main action. At most one on a screen | 40px high, 24px at the sides |
| Outlined | Other actions | The same, with a 1px outline |
| Icon | Back, remove, theme. Always with a label for screen readers | 40px circle |
| Chip | Choices and filters | 32px high, 8px corners, a check mark when selected |

- The label is a verb: "Analyse documents", not "OK".
- The area that reacts to a touch is 48px high, even when the button is smaller.
- Hover adds 8% of the text colour, and pressing adds 12%.
- While an action runs, its button is disabled and says what is happening.

## Upload

- A box with a 2px dashed outline and 12px corners, with a plus in the middle.
- It works with a click, with the keyboard, and by dropping files on it. While files are above it, the
  outline takes the primary colour.
- The limits are written in the box: number of files and size.
- Chosen files are listed below with name, size and a remove button.
- Problems appear directly below the box, and say which file and why.

## Text fields

A label above the field, always visible. Never use a placeholder as the label. Height 56px.

## Languages and themes

- Texts live in `locale/`. Leave room: German is often a third longer than English.
- Numbers, percentages and sizes go through the helpers, because languages write them differently.
- The language menu and the theme button are in the top bar on every screen.

## Keyboard and screen readers

- Everything works without a mouse, and the focus ring is always visible.
- A change on the page never moves the focus away from where the user is working.
- Motion lasts 0.2 seconds, and stops when the system asks for less motion.
