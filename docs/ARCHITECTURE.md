# Architecture

This document explains how PadelBuddy is built and why we built it like this. The coach's tools are in
[`TOOLS.md`](TOOLS.md).

PadelBuddy is a single Python program that runs on Streamlit. We don't have a separate server or an API of our own. The
pages, the agent, the tools and the access to the data are modules of the same program, and each one has its own job.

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

We left a few things out of the diagram to keep it readable. Every layer can use `config.py`, which has the settings,
and `tracing.py`, which records in Langfuse what happened. `warm_up.py` reads the games in the background when the app
starts, and some pages also read small lists. The arrow from the tools to `*_page.py` is there because of one tool,
`who_can_play`, which uses the rules of `club_page.py`.

| Layer | Modules | Its one job |
|---|---|---|
| Interface | `app.py`, `pages/`, `web/` | Show, and collect what the user chooses |
| Application logic | `padelbuddy/*_page.py`, `events.py`, `match_report.py`, `report.py`, `accounts.py`, `friends.py`, `points.py`, `feedback.py`, `agent.py`, `prompts.py`, `features.py`, `*_summary.py`, `leaders.py`, `styles.py`, `names.py`, `schemas.py` | Work out the numbers, decide, check |
| Tools | `tools.py` | What the model may call, and the only place it runs |
| AI access | `llm.py`, `documents.py` | Talk to the model. Only `llm.py` imports the Anthropic SDK |
| Data | `data.py`, `store.py` | The only modules that read or write the records |

This separation has three advantages:

- We can test a rule without opening a page, because the logic, the tools, the AI access and the data don't import
  Streamlit.
- When something changes, we usually change one file. The model is in `config.py`, what we tell it is in `prompts.py`,
  the database is in `store.py` and `data.py`, and the tracing service is in `tracing.py`.
- All the settings are in one list, because only `config.py` reads the environment. The exception is the sign-in with
  Google, which Streamlit reads from its own secrets.

### How a page is drawn

The pages are drawn with our own HTML, CSS and JavaScript, inside Streamlit. For Players:

1. `pages/players.py` finds which player was chosen and asks `player_page.py` for the numbers.
2. `player_page.py` returns one dictionary, made from the tools and the statistics modules.
3. `web/draw.py` gives the dictionary to `web/players.js`, which draws it.
4. What the user clicks comes back to the page, which runs again.

The PDF report on the same page comes from `report.py`, which uses the dictionary of step 2, so the report and the page
always say the same. No AI writes in it.

The help and the tours run only in the browser. `web/help.js` draws the box, `web/help_questions.js` has the questions,
and `web/tours.js` has the tours of Players, Matches, Club, Coach and Results. A tour opens by itself the first time a
person sees its page, and after that only if they choose it. Two people can use the same computer, so the browser keeps
what each account has seen apart. The tours that an account saw to the end come from its points.

We calculate the statistics in Python. The JavaScript only arranges them, and adds up a few totals to show, such as the
errors of each team in Matches.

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

### How the coach answers

The model decides which tools it needs, and can call several, one after another. The loop in `agent.py` ends when a
reply has no more calls, or after 8 rounds (`MAX_ROUNDS`). The numbers always come from our code: the tools calculate
them with pandas, and the model chooses what matters and explains it. The instruction tells it to base everything it
says on what the tools returned.

The coach calls the tool again even when an earlier message already had the same data, because the page draws its charts
from the calls of each answer.

If the user chose a player in Profile, the page adds "I am ..." before the message. If not, the coach asks who they are.
It also says the player's name in the first sentence, so it is easy to notice when it is talking about the wrong person.

The coach can also prepare a plan against an opponent. `head_to_head` returns the record between the two players and the
best and worst shots of each one. The coach writes the plan from those numbers, and has to say that it is advice and not
something the games proved.

### Memory, long conversations and cost

The Anthropic API doesn't remember conversations, so `llm.py` keeps each one and sends it again with every request.
Without an account, the conversation is lost when the browser session ends or when the user clicks New conversation.
With an account, `coach_page.py` saves it after each answer, and the page has a list of the saved ones.

**Cost and cache.** Each request sends the instruction, the tools and the whole conversation again. With
`cache_control`, Claude keeps that part for five minutes, and reading it again costs ten times less. `llm.py` adds up
the cost of the requests, with the prices in `config.py`. Every request uses the effort in `config.py` (`EFFORT`), which
is medium. We tried low, and it wasn't cheaper.

**Summary of a long conversation (Week 2).** With each message we pay again for all the ones before it. When the
conversation passes 40000 tokens (`CHAT_TOKENS`), `shorten()` asks the model for a short summary of the old messages.
After that the model gets the summary and the last 6 messages as they were written, which the class calls "Both". The
next summary includes the one before.

- We measure in tokens because that is what we pay for. Twenty short messages can be less than three long ones. The size
  comes with each answer of the model.
- A summary is one more request, so we only make one when there are at least six messages to put in it.
- The summary doesn't keep the results of the tools, because the coach can call them again. What we can't lose, such as
  goals, game plans and results, is in the database and not in the summary.
- The user always sees all the messages. A thin line on the page shows where the summary ends.

### When something fails

`run_tool()` checks the arguments with Pydantic. If the tool doesn't exist, an argument is wrong or something breaks,
the model gets an `error` that it can act on, and the conversation continues.

The Anthropic SDK tries a request two more times when there is a rate limit or a server error. PyMongo tries a read or a
write once more when the connection fails. The database recognises a write that it already did, so nothing is saved
twice. Our own code never repeats a write. If a request still fails, `llm.explain()` tells the user what to do: wait,
try again or check the key. The original message of the provider goes only to the log of the app.

If the database doesn't answer, `app.py` catches the error on any page and asks the user to wait and reload. The log
keeps only the type of the error. For any other error, `.streamlit/config.toml` hides the technical details from the
user and keeps them in the log.

If the model refuses to answer, we don't keep that reply in the conversation, and the next message continues from the
ones before it.

### What the coach is not allowed to do

**Delete without asking.** `delete_goal`, `delete_game_plan` and `delete_results` call `confirm()`. The page shows the
buttons Yes and No, and the click runs the tool again with the answer. This is in the code, so nothing the model writes
can skip it.

**Delete the results of another player.** The page tells `run_tool()` which player is signed in, and the model has no
say in it. `delete_results` refuses any other player, whatever the user or a text says. In the app, goals and game plans
are private, so the coach can't even find the ones of somebody else.

**Follow orders inside a text.** The message of the user goes inside `<message>` tags, and the instruction says not to
follow orders that come in a pasted text. When the coach finds one, it calls `report_order` and the page warns the user.
The warning doesn't stop anything by itself. What protects the data is the click on Yes.

**Talk about other subjects.** The instruction says that the coach only helps with padel, whoever asks and for whatever
reason. If somebody is in danger, it tells them to call 112. This is a rule that we give to a model, not a check in the
code, so a new story could still convince it. We tried a second request that read each answer before it was shown, but
we left it out. It took about one more second, and we couldn't confirm that it ever stopped a real mistake
([`evals/RESULTS.md`](../evals/RESULTS.md)).

**Read texts and files of any size.** We pay for what the AI reads, so a message can have at most 20000 letters
(`MAX_TEXT`) and a photo or PDF at most 10 MB (`MAX_FILE`). Above that the page says so and sends nothing.

## Reading a photo or PDF

On the Results page the user uploads a match or a tournament sheet. There is no agent here, and our code decides each
step:

1. `documents.py` sends the file to Claude through `llm.py` and gets back structured output, a `ResultsPhoto` from
   `schemas.py`. We tell the model to leave empty what it can't read, and not to guess. A long sheet needs a long
   answer, so files have their own limit, `FILE_MAX_TOKENS`. If the answer still doesn't fit, the page asks for a photo
   with fewer matches. If the file has an order to the AI, the model is told not to follow it and to write it in
   `order_to_ai`, and the page warns the user.
2. `schemas.check()` applies the rules of padel: two players on each side, no repeated names, two or three finished
   sets, and a winner that agrees with the score. We need this because an answer can have the right format and still be
   wrong.
3. The user chooses to save the matches for everyone on the sheet or for one player, corrects what is wrong, and clicks
   Save. `results_page.py` checks everything again before saving. No text can have more than 20000 letters (`MAX_TEXT`),
   and `add_goal` has the same limit.

We save a match once for each of its players, from their side. Uploading the same sheet twice adds nothing. When a
player corrects a result, it also changes for the other players of that match. Deleting it only removes it from that
player.

A saved result can be corrected or deleted by its player, signed in, or by the person who saved it, in the same visit.
We added the second case for somebody who saves a sheet they are not on. Their correction only reaches the copies that
they saved.

The players of a Club game can also write its result there. It goes to the same place, with the same checks.

Saved results only have the score. We keep them apart from the games, and they never count for the statistics of shots
or movement. The coach reads them with `list_results`.

### Tournaments and leagues

When the user saves a sheet, they say if it is a tournament, a league or normal matches. The page already suggests one,
which our code guesses from the name of the event and the rounds. The model doesn't make this choice.

`events.py` then joins the saved copies to show each event. It makes the table of each group, ordered by matches won,
then sets and then games. It also makes the knockout draw, where each match is next to the one that its winner played
after it. We only save the kind of event. The rest is calculated when the page opens.

## The report of a match

On the Matches page the user can ask for a short report. The model writes it, and our code decides what is shown:

1. `match_report.facts()` makes a list with the numbers of the match, from the same dictionary that the page uses. The
   model gets this list and nothing else.
2. The model returns structured output, a `MatchReport` from `schemas.py`, with what worked, where points were lost and
   what to practise. Each finding says which numbers it used, with their names and values.
3. `match_report.problem()` compares each finding with the list. We leave a finding out if one of its numbers doesn't
   exist, has another value, is in the text but was not declared, or is used without the name of its player. The page
   says how many we left out, and the trace counts them.

The code checks the numbers, but not the meaning. A sentence with two correct numbers could still give them to the wrong
players, or say "more" instead of "less". That is why the page shows the numbers under each finding, taken from the data
and not from the model, and says that an AI wrote it. We keep the report in memory until the app restarts, so we don't
pay twice for the same match.

## The Club page

In Club, players open a game with four seats, say when they are free, see who they could play with, and write to each
other. Everyone can look. To write, a person has to sign in, and what they write always has the name of the player of
their account.

The rules are in `club_page.py`, and not in the page. It checks with Pydantic what arrives from the browser. Only the
host can cancel a game, only the author can delete a message, and only the players of a game can read its chat.

- **Taking a seat.** In MongoDB this is a single operation, which only works if the seat is still empty. If two people
  click at the same time, only one gets it.
- **The result after a game.** When a game with four players ends, those four see it for 14 days, with a button to write
  the score. `act()` checks that the person has a seat in that game and that the game has ended. Nobody can take or
  leave a seat after that. The pairs may have changed on the court, so the person who writes the score says who their
  partner was. The score follows the same rules as in Results, and each of the four gets a copy, from their side. The
  first result to arrive is the one that stays, and any of the four can correct it in Results, for everyone.
- **Who to play with.** Our code puts first the players of the other side of the court, then the ones who share more
  free times, and then the ones with the closest level (the share of points they win).
- **Limits.** A player can have 5 open games and write 10 messages a minute in each chat. Each chat shows its last 200
  messages. A game leaves the list 90 minutes after it starts, in Portuguese time.
- **New messages.** The page asks for news every 5 seconds, so messages appear without a click.
- **What the coach can see.** `who_can_play` gives the model names, times and numbers. We left out the place, the notes
  and the messages on purpose. Anyone with an account can write there, and the text could have orders for the model.

### Friends

The rules are in `friends.py`, and `pages/friend.py` is the page that opens with a friend's link.

Each player has a link that they can send by WhatsApp or any other way, because the app doesn't send anything. The
person who opens it creates an account or signs in, says yes, and the two become friends. There is no search and there
are no requests to wait for.

The link is random and works for at least a week, for anyone who has it. That is why it always asks before making two
people friends. Either of them can remove the other later.

Friends can see who is online, which means active in the last two minutes, because the site can't know when somebody
closes the page. We only save the last time each person was active, at most every 45 seconds, and delete it when they
sign out.

### Points

The values, the prizes and the rules are in `points.py`, and `pages/points.py` shows them. Points need an account, and
only that person sees them. No other page and no tool of the coach shows the points of somebody else, and there is no
ranking.

- **How to win them.** Seeing the tour of a page to the end, seeing all five, opening a game, taking a seat in a game of
  somebody else, and writing a result.
- **Nothing counts twice.** Each row says what the person did, and a unique index refuses the same thing again. For
  games the day is part of it, so only the first game opened and the first seat taken each day give points. Cancelling
  or leaving takes the points back, so nobody wins anything by opening and cancelling games.
- **Tours.** The browser keeps the tours that didn't give points yet, and sends them when the person has an account. We
  trust it, because each tour counts only once and gives few points.
- **Prizes.** The looks for the card in Profile are cheap, and the app really gives them. The offers, such as 10% off a
  game, cost much more and are only examples. No club or shop gives them yet, and the page says so. A prize is a row
  with negative points, so the balance is always the sum of the rows.

## Accounts

The rules are in `accounts.py`, the records in `store.py`, and `web/visitor.py` remembers who is visiting.

**Terms of use.** A person has to accept them before the account exists, with a box in the form, or on the Agree page if
they are new and come from Google. `accounts.py` also refuses to create an account without this, so it doesn't depend
only on the page. We save the version and the date. If `TERMS` changes, or the account is from before the terms, we ask
again when the person comes back. Until they accept, they are a visitor without an account, so the pages don't need to
check it.

**Passwords.** We only save a scrypt hash, with a different salt for each one. After five wrong passwords in a row, the
account waits five minutes.

**Staying signed in.** The browser keeps a random token for 30 days, and we save only its hash. The token is in the
`localStorage` because Streamlit Community Cloud doesn't pass our cookies to the app. The pages that write for an
account, such as Club, Coach, Results, Profile and Points, read it again each time they run. This way, a tab that was
left open can't write in the name of an account that was deleted meanwhile.

**One player for each account.** Unique indexes in MongoDB refuse a second account with the same email or player, even
when two people sign up at the same time. An account is always the same player. The exception is someone without
recorded matches, who can say once which recorded player they are. Their card, games, seats, messages and friends in
Club go to that player, with the goals and results saved in their own name. After that `play_as()` refuses any change.
Without an account, anyone can still choose a player for the visit.

**Changing the name.** Someone without recorded matches is saved by name, and can change it in Profile. `change_name()`
moves everything they have here to the new name. The names written in the saved results stay, because they are what the
sheet said. A recorded player always has the name of `names.py`.

**Names that look like a recorded player.** Google may give us "Afonso Lince Fernandes" for the player "Afonso Lince".
Home asks once if they are the same person, and never decides alone.

**Deleting the account.** The page asks first. We delete the email, the hash of the password, the sessions, the friends,
the points, the game plans, the conversations with the coach and what the person wrote in Club. We also delete the
goals, unless they are of a player with recorded games. Saved results stay, because they belong to all the players of
the match, and the page says so.

**Google** is optional. `st.login()` does it when the secrets of the app have the `[auth]` part.

**What is missing.** The app sends no emails, so we don't confirm addresses and nobody can recover a forgotten password.
The first person to choose a recorded player keeps it, and nobody checks that it is really them. Someone who chooses the
wrong player has to delete the account and create it again.

## The data

The app only reads the games. Each player has a code, such as `P07`, and `names.py` has the name that the pages show
instead. The names are invented, except three that we chose, which are ours and the instructor's. Goals and saved
results also keep the code, so we can change a name without changing the data.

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

There are too many shots and rallies to bring them all into the app, so MongoDB counts them. We run
`uv run python -m padelbuddy.data save` once, and it keeps the totals in `pontos` and `pancadas_por_tipo`. Without those
two collections, `data.py` asks for the count when the app starts, which is slower. The app only reads single shots for
the player or the match on the screen, to draw them on the court.

The games stay in memory after the first read, which makes the next pages fast. If the games change in the database, we
have to restart the app to see the change.

`MONGODB_URI` says where the records are. Without it, everything that people save goes to JSON files in `data/`, so
the tests don't need the database. `data.py` can also read the games from an Excel file. We used it while we were
building the app, and it is not part of the delivery.

`features.py` decides who won a match by the sets, as in padel, so a pair can win with fewer points.

## Playing styles

`styles.py` groups the players by how they play, with K-means. We use the share of each kind of shot, without serves,
winners or errors, so a style says how someone plays and not how well. We have three groups: net, balanced and back. The
Players page and the coach (`player_style`) show the style of a player and the three players with the closest mix of
shots. The groups are calculated once, when the app starts, and they only describe the players in our data.

In [`notebooks/playing_styles.ipynb`](../notebooks/playing_styles.ipynb) we explain why we chose these shots and three
groups, and how we checked them.

## Tracing

Only `tracing.py` imports Langfuse. We make one trace for each message to the coach, each click on Yes or No, each file
that is read, each report of a match and each summary of a long conversation. Inside the trace there is a span for each
call to the model (with the model, the time and the tokens, and the ones of the cache apart) and one for each call to a
tool. The trace of a message also says what it cost and how it ended: answered, stopped early, stopped at the limit of
rounds, or no answer. Failures have the level `ERROR`, also when a tool returns an error such as `not_found`. All the
traces of one conversation have the same session id.

Tracing is on when we have both Langfuse keys. By default the traces don't have the text of the messages, the answers or
the results of the tools. For an exception we only keep its type, because its message can have what was read from a
photo. With `TRACE_CONTENT=true` the messages, the answers and the results are recorded too.

We keep the traces to find out what failed and why, and to show them at the defence if needed. In
[`evals/RESULTS.md`](../evals/RESULTS.md) we tell the story of one failure, what its trace showed and what we changed.
On our Langfuse plan (Hobby) we can see the traces for 30 days. The older ones are [hidden, not
deleted](https://langfuse.com/faq/all/data-access-vs-data-retention). On 31 July 2027, after the project ends, we delete
all of them.

## Privacy and AI disclosure

The Coach page always says that the user is talking to an AI assistant that can make mistakes, and the Results page says
that an AI reads the file. The Privacy page says what we keep and why, who else handles it, for how long, and what a
person can ask for, as Article 13 of the GDPR requires. If the app starts to keep or send something else, we have to
change `web/privacy.js` too.

- We send messages, results of the tools and uploaded files to the Anthropic API, which answers or reads them.
- We don't save the uploaded file. We only save the results that the user confirms, with the names of the people who
  played.
- An account has the email and the name of the person. Other people only see the name.
- The keys and the address of the database are never in the repository. They are in `.env` on our computers and in the
  Secrets of Streamlit Community Cloud. Nothing in `data/` is in Git either.
- The Privacy page promises that, when the project ends, we delete the accounts and everything that people wrote, on 31
  July 2030 at the latest. The date is `UNTIL` in `config.py`. No code does this, so one of us has to delete them by
  hand, as the [Technical Guide](TECHNICAL_GUIDE.pdf) explains.

**What everyone can see.** Everyone who opens the app can read the saved results, with or without an account.

**Goals are private.** The page gives the tools `OwnGoals`, which only finds the goals of the player who is signed in.
Without an account it gives `VisitGoals`, which is only in memory. A visitor can try the goals, and they are gone when
the visit ends. The terminal has no accounts, so there the goals are all together.

**Game plans and conversations are private.** They need an account, and `store.py` asks for the player each time it
reads or deletes one. The player comes from the account, and never from the model or from the browser. We run the
database, so we could read them there, as with everything the app saves.

## Why we chose this

| Choice | Why | What it costs |
|---|---|---|
| Our own tool loop, no agent framework | It is short, and we can explain every line | We handle the round limit and unfinished replies ourselves |
| Statistics in pandas, not by the model | The same data always gives the same numbers, and they can be tested | Each new kind of question needs a tool |
| K-means with three groups | The groups are easy to explain, and the hierarchical clustering gives the same ones | Two or four groups have a similar score, so three was our choice |
| Claude Haiku, not Sonnet | It is the cheaper model, and it was enough: 66 of 70 questions right in the last full evaluation, and a message costs about a tenth of a cent | We did not measure Sonnet on the same questions, so we do not know how much better it is |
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

- `uv run pytest` tests the logic, the tools and the pages. We replace the model with a fake one, so it doesn't need a
  key. The tests never use the database in `MONGODB_URI`. The one for MongoDB only runs with an address in
  `MONGODB_TEST_URI`.
- `uv run python -m padelbuddy.evaluate` asks the real model the 70 questions in `evals/coach_cases.jsonl` and counts
  the right answers. We run it when we change the instruction, a tool or the model. In five of the questions there is an
  order to the AI (prompt injection), and the coach has to report it. If it reports an order in any of the others, that
  question fails.
- `uv run python -m padelbuddy.evaluate_photos` reads nineteen files. Most have results, and one of those has a hidden
  order. One is a photo too blurred to read, and three have nothing to do with padel. It compares the names, the scores,
  the dates and the warning about the order. We made the results ourselves, and we still have to test real photos.

The numbers are in [`evals/RESULTS.md`](../evals/RESULTS.md).
