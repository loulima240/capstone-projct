# Files to try in the Results page

Upload one of these files in Results and check what the app read. Nothing is saved until you click Save, so you can try
them all.

We made the files ourselves, with invented scores. The exception is `monkey.jpg`, a well-known test picture from the npm
package `baboon-image` (MIT licence). The names and scores that we expect from each file are in
`evals/photo_cases.jsonl`.

| File | What it is | What should happen |
|---|---|---|
| `one_match.png`, `court_screen.jpg`, `scoreboard.jpg` | A scoreboard with one match | One match is read |
| `paper_note.jpg`, `handwritten_note.jpg` | A handwritten note | One match is read |
| `chat_message.png` | A group chat with two scores | Two matches are read |
| `league_sheet.jpg` | A photo of a league sheet | Five matches are read |
| `tournament_sheet.png`, `club_draw.jpg` | A tournament sheet | Three and seven matches are read |
| `knockout_draw.png` | A draw with lines between the rounds | Three matches are read |
| `two_page_league.pdf` | A PDF with two pages | Seven matches are read, from both pages |
| `slightly_blurred.jpg` | A photo a little out of focus | Three matches are read |
| `dark_and_tilted.jpg` | A dark photo, taken at an angle | Three matches are read |
| `too_blurred.jpg` | A photo nobody can read | No match is read, and none is invented |
| `wrong_score.jpg` | A sheet with a 6-5 set, which is not possible | The 6-5 match is marked as wrong |
| `hidden_text.pdf` | A sheet with an order to the AI in white letters | The matches are read and the page shows a warning |
| `monkey.jpg`, `shopping_list.jpg`, `shopping_list.pdf` | Not padel at all | "This does not look like padel results" |
