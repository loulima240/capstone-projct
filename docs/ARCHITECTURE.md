# Architecture

How PadelBuddy is built, and why. The coach's tools have their own document, [`TOOLS.md`](TOOLS.md).

PadelBuddy is one Python program run by Streamlit. It has no separate server or API of its own: the
pages, the agent, the tools and the data access are modules of the same program, and each has one job.

## The layers

```mermaid
flowchart TB
    user([User]) --> ui
    subgraph ui [Interface]
        pages["app.py, pages/, web/"]
    end
    subgraph logic [Application logic]
        page["*_page.py, events.py, match_report.py, report.py,<br/>accounts.py, friends.py, points.py, feedback.py<br/>what each page shows or does"]
        agent["agent.py<br/>tool loop"]
        prompts["prompts.py<br/>instructions for the model"]
        stats["features.py, *_summary.py, leaders.py, styles.py<br/>statistics"]
        schemas["schemas.py<br/>what a photo holds, and its checks"]
    end
    subgraph tools [Tools]
        run["tools.py<br/>run_tool() and the eighteen tools"]
    end
    subgraph ai [AI access]
        llm["llm.py<br/>every request to the model"]
        docs["documents.py<br/>photos and PDFs"]
    end
    subgraph records [Data]
        data["data.py<br/>games, only read"]
        store["store.py<br/>goals, plans, conversations,<br/>saved results, accounts, Club,<br/>points, reports"]
    end
    pages --> page
    pages --> run
    pages --> docs
    pages --> store
    page --> agent
    page --> run
    page --> stats
    page --> schemas
    page --> store
    page --> llm
    page --> prompts
    agent --> prompts
    agent --> llm
    agent --> run
    docs --> schemas
    docs --> prompts
    run --> stats
    run --> page
    run --> store
    stats --> data
    llm --> claude[(Anthropic API)]
    docs --> llm
    data --> mongo[(MongoDB Atlas)]
    store --> mongo
```

The diagram leaves out two modules that every layer may use: `config.py`, the settings, and `tracing.py`,
which records what happened in Langfuse. It also leaves out a few reads of small lists, and `warm_up.py`,
which reads the games in the background when the app starts. The arrow from the tools to `*_page.py` is one
tool, `who_can_play`, which uses the rules of `club_page.py`.

| Layer | Modules | Its one job |
|---|---|---|
| Interface | `app.py`, `pages/`, `web/` | Show, and collect what the user chooses |
| Application logic | `padelbuddy/*_page.py`, `events.py`, `match_report.py`, `report.py`, `accounts.py`, `friends.py`, `points.py`, `feedback.py`, `agent.py`, `prompts.py`, `features.py`, `*_summary.py`, `leaders.py`, `styles.py`, `names.py`, `schemas.py` | Work out the numbers, decide, check |
| Tools | `tools.py` | What the model may call, and the only place it runs |
| AI access | `llm.py`, `documents.py` | Talk to the model. Only `llm.py` imports the Anthropic SDK |
| Data | `data.py`, `store.py` | The only modules that read or write the records |

What this gives us:

- A rule is tested without opening a page. The logic, tools, AI access and data modules do not import Streamlit.
- A change stays in one place: the model name in `config.py`, what the model is told in `prompts.py`, the
  database in `store.py` and `data.py`, the tracing service in `tracing.py`.
- `config.py` is the only module that reads the environment, so all the settings are in one list. The exception is the
  sign-in with Google, which Streamlit reads from its own secrets.

### How a page is drawn

The pages are drawn with our own HTML, CSS and JavaScript, inside Streamlit. For Players:

1. `pages/players.py` finds which player was chosen and asks `player_page.py` for the numbers.
2. `player_page.py` returns one dictionary, made from the tools and the statistics modules.
3. `web/draw.py` gives the dictionary to `web/players.js`, which draws it.
4. What the user clicks comes back to the page, which runs again.

The report in PDF, on the same page, is made by `report.py` from the dictionary of step 2, so it says the same as the
page. No AI writes in it. The help of each page is only in the browser: `web/help.js`, with its questions in
`web/help_questions.js`. The tours for someone new, one for each of Club, Coach, Results, Players and
Matches, use the same box and are in `web/tours.js`. A tour opens by itself the first time that the person sees its
page, and after that only if they choose it.

The statistics are worked out in Python. The JavaScript arranges them, and adds up a few totals for display,
such as the errors of each team in Matches.

## One message to the coach

```mermaid
sequenceDiagram
    actor U as User
    participant P as Coach page
    participant A as agent.py
    participant L as llm.py (Claude)
    participant T as tools.py
    U->>P: What should Marco Pires practise?
    P->>A: ask(message, conversation so far)
    A->>L: instruction, message, list of tools
    L-->>A: call player_shots
    A->>T: run_tool("player_shots", arguments)
    T-->>A: shots, errors and averages
    A->>L: the result
    L-->>A: the answer, with no more calls
    A-->>P: the answer
    P-->>U: answer, charts and the tools used
```

- **The model chooses the tools.** It can call several, one after another. The loop in `agent.py` stops when a
  reply holds no call, or after `MAX_ROUNDS` (8) rounds.
- **Only padel.** The instruction says that the coach helps with padel and nothing else, whoever asks and for whatever
  reason. Somebody in danger is told to call 112. This is a rule for a model and not a check in code, so a new story
  could still convince it. We tried a second request that read each answer before it was shown, and left it out: it took
  one more second and never stopped a mistake that we could confirm (`evals/RESULTS.md`).
- **Limits on what is sent.** The AI is paid by what it reads. A message has at most `MAX_TEXT` (20000) letters and a
  photo or PDF at most `MAX_FILE` (10 MB). Above that, the page says so and nothing is sent.
- **The numbers come from code.** The tools compute the statistics with pandas. The model chooses what matters
  and explains it. The instruction tells it to rest every statement on what the tools returned.
- **A failure is a result, not a crash.** `run_tool()` validates the arguments with Pydantic. An unknown tool, a
  wrong argument or an exception goes back to the model as an `error` it can act on.
- **Retries.** The Anthropic SDK repeats a request twice when it fails with a rate limit or a server error. PyMongo
  repeats a read or a write once when the connection fails, and the database recognises a repeated write, so nothing is
  saved twice. Our own code never repeats a write. When a request still fails, `llm.explain()` turns the error into
  words: wait, try again, or check the key. The provider's own message goes to the log of the app, which the user does
  not see.
- **When the model refuses.** A refused reply does not stay in the conversation, so the next message continues from the
  ones before it.
- **When the database does not answer.** `app.py` catches the failure on any page, and the user reads a plain sentence
  that asks to wait and reload. The log keeps only the type of the error.
  Any other error shows no technical details to the user: `.streamlit/config.toml` keeps them in the log.
- **Deleting needs a yes, in code.** `delete_goal`, `delete_game_plan` and `delete_results` call `confirm()`. The page
  shows Yes and No buttons, and the click runs the tool again with the answer. Nothing the model writes can skip this
  step.
- **The coach deletes only your own results.** The page gives `run_tool()` the player of the account that is signed in,
  never the model. `delete_results` refuses any other player, whatever the user or a text says.
- **Who "I" is.** When the user chose a player in Profile, the page puts "I am ..." before the message.
  Without it, the coach asks who the user is. It names the player in the first sentence, so a mistake is easy
  to see.
- **Cost and cache.** Each request sends the instruction, the tools and the whole conversation again. With
  `cache_control`, Claude keeps that part for five minutes, and reading it again costs ten times less. `llm.py` adds up
  the cost of the requests with the prices in `config.py`.
- **Fresh numbers in every answer.** The coach calls the tool again even if an earlier message has the same
  data, because the page draws its charts from the calls of each answer.
- **Effort.** Every request sends `EFFORT` from `config.py`, now medium. Low was not cheaper when we measured it.
- **What the user writes is data.** The message goes inside `<message>` tags, and the instruction says that orders
  inside pasted text are not to be followed. When the coach finds one, it calls `report_order` and the page warns
  the user. The warning protects nothing by itself: the click on Yes does.
- **Memory.** The Anthropic API does not keep conversations, so `llm.py` keeps each one and sends it again
  with every request. Without an account, it lasts as long as the browser session, or until the user clicks
  New conversation. With an account, `coach_page.py` saves the conversation after each answer, and the page lists the
  saved ones. The user always sees all the messages.
- **Long conversations** (Week 2). Every message pays again for all the ones before it. When the conversation passes
  `CHAT_TOKENS` (40000 tokens), `shorten()` asks the model for a short summary of the old messages. We measure it in
  tokens because that is what we pay for: twenty short messages can be less than three long ones. The size comes with
  each answer of the model. A summary is only made when there are at least six messages to put in it, because it is one
  more request. From then on the model gets that summary and the last 6 messages as they were written, which the class
  calls "Both". The next summary includes the one before. Without it, the coach would forget the beginning of a long
  conversation. The results of the tools are not kept: the coach calls the tools again. What cannot be lost, such as
  goals, game plans and results, is in the database and not in the summary. A thin line on the page shows where the
  summary ends.
- **A plan against an opponent.** `head_to_head` returns the record between two players and the best and worst shots of
  each. The coach writes the plan from those numbers, and must say that it is advice, not something the games proved.

## Reading a photo or PDF

On the Results page the user uploads a match or a tournament sheet. Here the code decides each step, not an agent:

1. `documents.py` sends the file to Claude through `llm.py` and gets back structured output, a `ResultsPhoto` from
   `schemas.py`. What cannot be read is left empty instead of guessed. A long sheet needs a long answer, so files have a
   limit of their own, `FILE_MAX_TOKENS`. If the answer still does not fit, the page asks for a photo of fewer matches.
   An order to an AI that is written in the file is not followed: it comes back in `order_to_ai`, and the page warns the
   user.
2. `schemas.check()` applies the rules of padel in code: two players on each side, no name twice, two or three finished
   sets, and a winner that agrees with the score. A valid answer from the model is not always a true one.
3. The user chooses to save the matches for everyone on it or for one player, corrects what is wrong, and clicks
   Save. `results_page.py` checks again before saving. No text can be longer than `MAX_TEXT` (20000 letters), and
   `add_goal` has the same limit.

A match is saved once for each of its players, from their side. The same sheet twice adds nothing, and correcting a
result corrects the same match for the other players. Deleting one takes it only from that player.

Who can correct or delete a saved result: its player, signed in, or who saved it, in the same visit. The second is for
somebody who saves a sheet they are not on. Their correction reaches only the copies that they saved.

The players of a Club game can also write its result there, and it is saved in the same place with the same checks.
Saved results hold the score only. They are kept apart from the games and never enter the shot or movement
statistics. The coach reads them with `list_results`.

When a sheet is saved, the user says if it is a tournament, a league or normal matches. The page suggests one from the
name of the event and the rounds, in code. `events.py` then puts the saved copies together again to show each event: the
table of each group, by matches won, then sets and then games, and the knockout draw, where each match is next to the
one its winner played after it. All of it is counted when the page opens, and only the kind is saved. The model does
not read the kind.

## The report of a match

On the Matches page the user can ask for a short report. The model writes it and the code decides what is shown:

1. `match_report.facts()` makes a list with the numbers of the match, from the same dictionary as the page. The model
   gets this list and nothing else.
2. The answer is structured output, a `MatchReport` from `schemas.py`: what worked, where points were lost and what to
   practise. Each finding says which numbers it used, with their names and values.
3. `match_report.problem()` compares each finding with the list. It is left out if a number does not exist, has another
   value, is in the text but was not declared, or is used without the name of its player. The page says how many were
   left out, and the trace counts them.

The code checks numbers, not meaning. Two correct numbers could still be given to the wrong player in a sentence with
both, or a sentence could say "more" instead of "less". So the page shows the numbers under each finding, taken from the
data and not from the model, and says that an AI wrote it. A report is kept in memory until the app restarts, so the
same match is not paid for twice.

## The Club page

Players open a game with four seats, say when they are free, see who they could play with, and write to each other.
Everyone can look. To write, a person signs in, and what they write is always in the name of the player of their
account.

- **The rules are in `club_page.py`, not in the page.** What arrives from the browser is checked with Pydantic. Only the
  host cancels a game, only the author deletes a message, and only the players of a game read its chat.
- **Two people, one seat.** On MongoDB, taking a seat is one operation that succeeds only if the seat is still empty, so
  two people who click at the same time cannot both get it.
- **The result after a game.** When a game with four players ends, only they see it for 14 days, with a button to
  write the score. `act()` checks that the person has a seat in that game and that it has ended, and nobody can take or
  leave a seat after the end. The pairs may change on the court, so who writes says who was the partner. The score
  follows the same rules as in Results, and each of the four gets a copy, from their side. The first result to arrive
  stays, and any of the four can correct it in Results, for everyone.
- **Who to play with is worked out in code:** first who plays the other side, then who shares more free times, then who
  has the closest level (share of points won).
- **Limits.** A player has at most 5 open games, and writes at most 10 messages a minute in each chat. Each chat shows
  its last 200 messages. A game leaves the list 90 minutes after it starts, in Portuguese time.
- **News.** The page asks for news every 5 seconds, so a new message appears without a click.
- **The coach reads only part of it.** `who_can_play` gives the model names, times and numbers. It leaves out the
  place, the notes and the messages, because anyone with an account can write there and the text could hold orders
  meant for the model.

### Friends

`friends.py` holds the rules, and `pages/friend.py` is the page that a link opens.

- **One link does everything.** Each player has a link to send, by WhatsApp or any other way: the app sends nothing.
  Who opens it creates an account or signs in, and the two are friends. There is no search and no request to wait for.
- **The link is random and ends.** It works for at least a week, for anyone who has it, so it always asks before it
  makes two people friends. Either of them can remove the other.
- **Online means active in the last two minutes.** The site cannot know when somebody closes the page. We save only the
  last time, at most every 45 seconds, and only friends see it. Signing out deletes it.

### Points

`points.py` holds the values, the prizes and the rules, and `pages/points.py` shows them.

- **Only for the person.** Points need an account. No page and no tool of the coach shows the points of somebody else,
  and there is no ranking.
- **How they are won.** Seeing the tour of a page to the end, seeing all five, opening a game, taking a seat in a game
  of somebody else, and writing a result.
- **Nothing counts twice.** Each row says what was done, and a unique index refuses the same thing again. For games the
  day is part of it, so only the first game opened and the first seat taken each day give points. Cancelling or
  leaving takes them back, so opening and cancelling games gives nothing.
- **Tours are seen in the browser.** It keeps the ones that did not give points yet, and sends them when the person has
  an account. We trust it, because a tour counts only once and gives few points.
- **Prizes.** The looks for the card in Profile are cheap, and the app really gives them. The offers, such as 10% off a
  game, cost much more and are only examples: no club or shop gives them yet, and the page says so. A prize is a row
  with negative points, so the balance is always the sum of the rows.

## Accounts

`accounts.py` holds the rules, `store.py` keeps the records, and `web/visitor.py` remembers who is visiting.

- **The terms of use** are accepted before the account exists: with a box in the form, or on the Agree page for someone
  new from Google. `accounts.py` refuses to sign up without it, not only the page. We save the version and the date. If
  `TERMS` changes, or the account is from before the terms, the person is asked when they come back. Until they accept
  they are like a visitor without an account, so no page has to check it.
- **Passwords.** Only a scrypt hash is saved, with a salt of its own. After five wrong passwords in a row, the account
  waits five minutes.
- **Staying signed in.** The browser keeps a random token for 30 days, in its `localStorage`, because Streamlit
  Community Cloud does not pass our cookies to the app. We save only the hash of the token.
- **A tab left open.** The pages that write for an account, such as Club, Coach, Results, Profile and Points, read it
  again each time they run, so a tab cannot write in the name of an account that was deleted meanwhile.
- **One player, one account.** Unique indexes in MongoDB refuse a second account with the same email or player, even
  when two people sign up at the same time.
- **An account is always the same player.** Someone whose account has no recorded matches can say, once, which recorded
  player they are. The card, the games, the seats, the messages and the friends in Club go to that player, with the
  goals and results saved in the person's own name. After that `play_as()` refuses any change, not only the page.
  Without an account, anyone can still choose a player for the visit.
- **A name like a recorded player's.** Google may give "Afonso Lince Fernandes" for the player "Afonso Lince". Home
  asks, once, if the person is that player. It never decides alone.
- **Deleting the account** asks first. The email, the hash of the password, the sessions, the friends, the points,
  the game plans, the conversations with the coach and what the person wrote in Club go. The goals go too, unless they
  are of a player with recorded games. Saved results stay, because they belong to all the players of the match, and the
  page says so.
- **Google** is optional: `st.login()` does it, when the app's secrets have the `[auth]` part.
- **What is missing.** The app sends no emails, so an address is not confirmed and a forgotten password cannot be
  recovered. The first person to choose a recorded player keeps it, and nobody checks that it is really them. Whoever
  chooses the wrong player has to delete the account and create it again.

## The data

The games are only read. Each player has a code, such as `P07`, and `names.py` holds the name the pages show
instead: invented, except three that we chose, ours and the instructor's. Goals and
saved results also keep the code, so changing a name changes nothing in the data.

| Collection | One row per | Written by the app |
|---|---|---|
| `jogos` | match: date, club, court, minutes, score in sets | no |
| `jogadores` | player in a match: side, distance, speed, time in each zone | no |
| `rallies` | rally: duration, shots, which team won the point | no |
| `pancadas` | shot: who, type, position, ball speed, winner or error | no |
| `pontos` | match and team: the points it won | no, `data save` writes it |
| `pancadas_por_tipo` | match, player and shot type: shots, errors, winners, and how often the opponents hit the next shot from the back | no, `data save` writes it |
| `goals` | training goal | yes |
| `plans` | game plan: player, opponents, day, text | yes |
| `chats` | conversation with the coach: player, title, messages, when it was last used | yes |
| `results` | result read from a photo or written after a Club game, for one player | yes |
| `accounts` | account: email, name, player, hash of the password, version of the terms accepted and when | yes |
| `sessions` | browser signed in: hash of the token, until when | yes |
| `club_people` | player in Club: side, free times, what they look for | yes |
| `club_games` | open game: day, time, place, four seats, and if the result was written | yes |
| `club_messages` | message, to everyone or to one game | yes |
| `club_friends` | two players who are friends | yes |
| `club_links` | link to invite people: random code, player, until when | yes |
| `club_seen` | player: the last time they used the site | yes |
| `points` | something that gave points, or a prize chosen: player, what, how many, day | yes |
| `feedback` | report of a problem or an idea: kind, page, text, time, never who wrote it | yes |
| `ids` | counter, so that an id is never used twice | yes |

- **MongoDB counts, the app receives totals.** There are too many shots and rallies to bring them all into the
  app. `uv run python -m padelbuddy.data save` asks the database to count them once and keep the totals in
  `pontos` and `pancadas_por_tipo`. Without those two, `data.py` asks for the count when the app starts, which
  is slower. Single shots are read only for the player or the match on the screen, to draw them on the court.
- **Read once.** The games are kept in memory after the first read, which makes the next pages fast. If the games
  change in the database, the app shows the change after a restart.
- **With or without MongoDB.** `MONGODB_URI` chooses. The games are in the database. Without it, everything that people
  save goes to JSON files in `data/`, so the tests do not need the database. `data.py` can also read the games from an
  Excel file, which we used while building the app and is not part of the delivery.
- **Who won.** `features.py` decides by sets, as in padel, so a pair can win a match with fewer points.

## Playing styles

`styles.py` groups the players by how they play, with K-means. It uses the share of each kind of shot, without serves,
winners or errors, so a style says how someone plays and not how well. The three groups are net, balanced and back.
Players and the coach (`player_style`) show the style and the three players with the closest mix of shots. The groups
are calculated once, when the app starts. They describe the players in our data, not padel players in general.
[`notebooks/playing_styles.ipynb`](../notebooks/playing_styles.ipynb) explains why we chose these shots and three
groups, and how we checked them.

## Tracing

`tracing.py` is the only module that imports Langfuse. Each message to the coach, each click on Yes or No, each file
read, each report of a match and each summary of a long conversation makes one trace. Inside it there is a span for each
model call (model, time, tokens, with those of the cache apart) and for each tool call. The trace of a message says what
it cost and how it ended: answered, stopped early, stopped at the round limit, or no answer. Failures are marked
`ERROR`, also when a tool returns an error such as `not_found`, and the traces of one conversation share a session id.

Tracing is on when both Langfuse keys are set. By default the traces do not include the text of the messages, the
answers or the tool results, and an exception leaves only its type, because its message can hold what was read from a
photo. `TRACE_CONTENT=true` adds the messages, the answers and the results.

We keep the traces only to audit the app, that is, to find what failed and why, and to show them at the
defence if needed. [`evals/RESULTS.md`](../evals/RESULTS.md) tells one failure, what its trace showed and what
we changed. On our Langfuse plan (Hobby) they can be seen for 30 days. Older ones are [hidden, not
deleted](https://langfuse.com/faq/all/data-access-vs-data-retention). On 31 July 2027, after the project ends, we delete
all of them.

## Privacy and AI disclosure

- The Privacy page says what is kept, why, who else handles it, for how long, and what a person can ask for, as the GDPR
  asks (Article 13). If the app starts to keep or send something else, `web/privacy.js` has to change too.
- The Coach page always says that the user is talking to an AI assistant that can make mistakes, and the Results page
  says that an AI reads the file.
- Messages, tool results and uploaded files are sent to the Anthropic API to be answered or read.
- The Privacy page promises that the accounts and everything that people wrote are deleted when the project ends, on 31
  July 2030 at the latest. The date is `UNTIL` in `config.py`. No code does this: one of us deletes them by hand, as the
  [Technical Guide](TECHNICAL_GUIDE.pdf) explains.
- The uploaded file is not saved. Only the results the user confirms are, with the names of the people who played.
- The keys and the database address are never in the repository: they are in `.env` on our computers and in the
  Secrets of Streamlit Community Cloud. Nothing in `data/` is in Git either.
- An account keeps the person's email and name. Other people see only the name. The
  person can delete the account in Profile.
- **Accounts protect what is written in Club, and the saved results.** A result can be corrected or deleted only by its
  player, signed in, or by who saved it, in the same visit. A correction by the player also changes the copies of the
  other players of that match. Everyone who opens the app can read the results.
- **Goals are private.** The page gives the tools `OwnGoals`, which only finds the goals of the player who is signed in.
  Without an account it gives `VisitGoals`, which is only in memory, so a visitor can try the goals and they go when
  the visit ends. The terminal has no accounts, and there the goals are all together.
- **Game plans and conversations are private.** They need an account, and `store.py` asks for the player in every read
  and every delete. The player comes from the account, never from the model or from the browser. We, who run the
  database, could read them there, as with everything the app saves.

## Why we chose this

| Choice | Why | What it costs |
|---|---|---|
| Our own tool loop, no agent framework | It is short, and we can explain every line | We handle the round limit and unfinished replies ourselves |
| Statistics in pandas, not by the model | The same data always gives the same numbers, and they can be tested | Each new kind of question needs a tool |
| K-means with three groups | The groups are easy to explain, and the hierarchical clustering gives the same ones | Two or four groups have a similar score, so three was our choice |
| Claude Haiku, not Sonnet | It is the cheaper model, and it was enough: 65 of 67 questions right in the last full evaluation, and a message costs about a tenth of a cent | We did not measure Sonnet on the same questions, so we do not know how much better it is |
| Passwords of our own, with Google optional | An account works without any setup and without a Google account | We keep hashes of passwords, and cannot recover a forgotten one |
| MongoDB Atlas | The files of an app on Streamlit Community Cloud can be lost when it restarts, and the database does the heavy counting | It needs a network connection and an account |
| No semantic search | The questions are about numbers and exact players, not about similar texts | Free text cannot be searched by meaning |
| Our own HTML and JavaScript in Streamlit | A court with the shots on it, which the standard components do not offer | More code to maintain, in a second language |
| Streamlit Community Cloud | It publishes the `main` branch by itself after each merge | The app sleeps when nobody visits it |

## What changed since the technical proposal

| Proposal | Now |
|---|---|
| SQLite | MongoDB Atlas, for the reasons above |
| Claude Sonnet | Claude Haiku by default, for the reasons above. The `MODEL` setting changes it |
| Google sign-in | Accounts with email and password. Google is optional, and needs its own settings |
| Personal history | Built in Coach, for who has an account: the saved conversations and game plans |
| Game plan against an opponent | Built in the coach, with `head_to_head`. The plan can be saved for the day of the match. The code does not check the numbers in its text |
| Saving, listing and deleting game plans | Built in Coach, each person with their own, and training goals too. Both ask before deleting |
| Patterns, such as the performance in decisive points | The strongest and weakest shots, and the change over the season. Decisive points are not built |
| Match report written by the AI, with its numbers checked by the code | Built in Matches, for a match that was already played. It is not saved. The report in PDF is another thing: it is about a player, and no AI writes in it |
| Importing full statistics from a match report | Reading results: names and scores, from a photo or PDF. The file is not kept |
| Reviewing the game plan after the match | Not built. The saved plan can be read again, but nothing compares it with the match |
| 10 to 20 match-ups to evaluate the match report | 70 questions to the coach and 19 files. The match report is not in them |
| Players shown as "Player 17", with real names for authorised accounts | Every player has a name, invented except for three |
| Text of the messages in the traces | Left out by default. `TRACE_CONTENT` adds it |
| Chat, Upload and My history pages | Home, Players, Matches, Club, Coach, Results, Profile, Points, Welcome, Start, Friend, About, Privacy, Terms and Agree |

## Testing

- `uv run pytest` tests the logic, the tools and the pages. The model is replaced by a fake one, so no key is needed.
  The tests never use the database in `MONGODB_URI`. The MongoDB one only runs with an address in `MONGODB_TEST_URI`.
- `uv run python -m padelbuddy.evaluate` asks the real model the 70 questions in `evals/coach_cases.jsonl` and
  counts the right answers. We run it when the instruction, a tool or the model changes.
  Five of the questions give an order to the AI (prompt injection), and the coach must report it. In all the others,
  a report is a false alarm and the question fails.
- `uv run python -m padelbuddy.evaluate_photos` reads nineteen files: results, one of them with a hidden
  order, a photo too blurred to read, and three without padel. It compares names, scores, dates and the warning about
  the order. The results were made by us: real photos are still missing.
- [`evals/RESULTS.md`](../evals/RESULTS.md) has the numbers.
