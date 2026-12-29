// The questions of the help, for each page of the menu: three to five a page. To give help to a new page, add
// its name here: help.js puts the ? in its menu. `ask` is the question, `answer` a short answer, and `at` says
// which part of the page it is about, as in style.css; with a comma, it is the first one that is on the screen.
// Written as JSON (names in quotes, no comma after the last one), so that tests/test_help.py can read it.
const HELP = {
  "Home": [
    { "ask": "Where do I find my matches?", "at": ".front .go [data-find], .search",
      "answer": "Choose Find your name and write the first letters. Your page opens with your shots, your season and your partners." },
    { "ask": "What are these numbers?", "at": ".plan",
      "answer": "Everything recorded this season: the players, the matches, the points and each shot. The rest of the site is worked out from them." },
    { "ask": "How is the top of the season decided?", "at": ".chips",
      "answer": "Choose what to order by, and the list changes. Only players with enough matches count, and the line under the list says how many." },
    { "ask": "What can I do on each page?", "at": ".tile",
      "answer": "Each picture opens a page. After the players come the matches, the coach that answers your questions, and the results you save from a photo." }
  ],
  "Players": [
    { "ask": "How do I see another player?", "at": "#pb-player",
      "answer": "Choose Another player and write a name. You can also press the / key on any page." },
    { "ask": "What do the colours on the court mean?", "at": ".view",
      "answer": "The brighter the area, the more shots were hit there. Winners and Errors show a dot for each one in the last matches. Drag the court to turn it." },
    { "ask": "How do I know which shot to practise?", "at": ".shots .row[aria-pressed=true], .shots .row",
      "answer": "Each bar is how often a shot ends in an error, and the upright line is the average of all players. A bar that goes past the line needs work." },
    { "ask": "Is the player getting better?", "at": ".season svg",
      "answer": "The line is the share of points won in each month. Above the dotted line, the player won more than half of them." },
    { "ask": "How is the best partner chosen?", "at": ".mates h2",
      "answer": "It is the partner with whom the player wins the biggest share of points. Partners with only a few matches together do not count." }
  ],
  "Matches": [
    { "ask": "How do I find a match?", "at": ".finds",
      "answer": "Choose a player to see only their matches, then go to a newer or an older one. The whole list is at the end of the page." },
    { "ask": "What is moving on the court?", "at": ".view",
      "answer": "Rallies plays the longest rallies again. Errors and Winners show where each one was hit, yellow for the near team and white for the far one." },
    { "ask": "What separated the two teams?", "at": ".apart .chips, .apart h2",
      "answer": "Compare the errors, the winners or all the shots. The longer bar is the team that hit more of that shot." },
    { "ask": "How did each player do?", "at": ".four button",
      "answer": "Each player has their winners, errors, shots and the distance they ran. Choose one to open their page." }
  ],
  "Club": [
    { "ask": "Do I need an account?", "at": ".clubtop .next",
      "answer": "Everyone can look. To take a seat, open a game or write in the chat, you sign in, and nobody else can write in your name." },
    { "ask": "How do I join a game?", "at": ".courts, .opens .dark",
      "answer": "Each court is a game, and a + is a free seat. Choose the side you want to play on. With no games yet, you can open the first one." },
    { "ask": "How do I open a game?", "at": ".clubtop [data-open]",
      "answer": "Choose the day, the time and the place, and the others take the seats. This does not book the court: you still do that with the club." },
    { "ask": "What are my free times for?", "at": ".week, .yours h2",
      "answer": "Mark when you can usually play. The site then suggests players who are free at the same times, first those who play the other side." },
    { "ask": "Who can read the chat?", "at": ".rooms",
      "answer": "Everyone reads the chat of the club. Each game has its own chat, only for its players. Do not write phone numbers or addresses." }
  ],
  "Coach": [
    { "ask": "What can I ask the coach?", "at": ".starts, .write form",
      "answer": "What to practise, who to play with, or how to beat an opponent. A new conversation starts with some questions to choose from." },
    { "ask": "How do I ask my own question?", "at": ".write form",
      "answer": "Write it here in your own words, with the name of the player, and choose Send. The answer takes a few seconds." },
    { "ask": "How do training goals work?", "at": ".goals",
      "answer": "Ask the coach to save a goal, and it stays here. To delete one, choose Delete and then confirm." },
    { "ask": "Can I trust the answers?", "at": ".write small",
      "answer": "The numbers come from the recorded matches, but the coach is an AI and can make mistakes. Under each answer you can open what it looked at." }
  ],
  "Results": [
    { "ask": "How do I save a result?", "at": ".up, .dropin h1",
      "answer": "Choose a photo or a PDF of the score sheet. An AI reads it, you check it, and you save it for everyone on the sheet or for one player." },
    { "ask": "What makes a good photo?", "at": ".paper",
      "answer": "The whole sheet, straight, in good light, with the names and the scores easy to read. If something was read wrong, correct it before you save." },
    { "ask": "Where are the saved results?", "at": "#pb-who, .kept h2",
      "answer": "In this part of the page: choose a player to see theirs. You can correct or delete what you save until you reload the site. If you sign in, your own results at any time." },
    { "ask": "Do they change my statistics?", "at": ".kept .lead-in",
      "answer": "No. A photo only has the score, so these results stay apart from the shots and the movement on the page of each player." }
  ],
  "Profile": [
    { "ask": "How do I choose my player?", "at": "#pb-me",
      "answer": "Choose this button and find your name. The other pages then open on you. With an account, that player is yours alone." },
    { "ask": "What is on my card?", "at": ".card",
      "answer": "Your place among the players, your side of the court, the points and matches you won, how much you run and your time at the net." },
    { "ask": "Where are my goals and my results?", "at": ".mine, .card",
      "answer": "Under the card, after you choose your player. From there you open the coach, your saved results and your page." },
    { "ask": "Can I delete my account?", "at": ".signed, #pb-me",
      "answer": "Yes. With an account, Delete my account is next to Sign out, and the page asks before it deletes. Your email and what you wrote in the Club go with it." },
    { "ask": "How do I change my password?", "at": ".signed, #pb-me",
      "answer": "With an account, choose Change password, next to Sign out. If you sign in with Google, you can choose a first password there." }
  ],
  "Welcome": [
    { "ask": "What do I get with an account?", "at": ".firsts",
      "answer": "You can join games and write in the Club, always in your own name, and your goals and results are waiting for you the next time." },
    { "ask": "Can I look without an account?", "at": ".look",
      "answer": "Yes. Choose Look around first. Every page is open to read, and you can create the account later with Join, in the menu." },
    { "ask": "What if I have no recorded matches?", "at": ".later",
      "answer": "You can still find people to play with, set goals and save your scores. These numbers come when your matches are recorded." },
    { "ask": "What if I forget my password?", "at": ".front .next",
      "answer": "Choose Sign in: under the password, the window says how to get a new one. To change a password that you know, open Profile." }
  ],
  "About": [
    { "ask": "Where do I start?", "at": ".path button",
      "answer": "Create your account, or say who you are if you have one. Then the other pages open on you. Each line opens the page it is about." },
    { "ask": "What if I have no matches recorded?", "at": ".know",
      "answer": "You can still find games in Club and save scores in Results. The statistics need recorded matches." },
    { "ask": "Where do the numbers come from?", "at": "#how .trio",
      "answer": "Our code works out the statistics from the recorded shots. The coach only looks them up and explains them." },
    { "ask": "Who made PadelBuddy?", "at": ".duo",
      "answer": "Two Data Science students at NOVA IMS, both from Cascais, as the final project of their degree." }
  ]
};
