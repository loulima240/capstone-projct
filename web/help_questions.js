// The questions of the help, three to five for each page of the menu. To add help to a new page, add its
// name here, and help.js puts the ? in its menu. `ask` is the question, `answer` is a short answer, and
// `at` is a CSS selector for the part of the page. If it has a comma, we use the first one that is on the
// screen. It is written as JSON (names in quotes, no comma after the last one), so that
// tests/test_help.py can read it.
const HELP = {
  "Home": [
    { "ask": "Where do I find my matches?", "at": ".front .go [data-find], .search",
      "answer": "Choose Find your name and write the first letters. Your page opens with your shots, your season and your partners." },
    { "ask": "What are these numbers?", "at": ".plan",
      "answer": "Everything recorded this season: the players, the matches, the points and each shot. The rest of the site is worked out from them." },
    { "ask": "How is the top of the season decided?", "at": ".chips",
      "answer": "Choose what to order by, and the list changes. Players join the list once they have enough matches, and the line under it says how many." },
    { "ask": "What can I do on each page?", "at": ".tile",
      "answer": "Each picture opens a page. After the players come the matches, the coach that answers your questions, and the results you save from a photo." }
  ],
  "Players": [
    { "ask": "How do I see another player?", "at": "#pb-player",
      "answer": "Choose Another player and write a name. You can also press the / key on any page." },
    { "ask": "What do the colours on the court mean?", "at": ".view",
      "answer": "The brighter the area, the more shots were hit there. Winners and Errors show a dot for each one in the last matches. Drag the court to turn it." },
    { "ask": "How do I know which shot to practise?", "at": ".shots .row[aria-pressed=true], .shots .row",
      "answer": "Each bar is how often a shot ends in an error, and the upright line is the average of all players. A bar that goes past the line is the shot to work on." },
    { "ask": "Is the player getting better?", "at": ".season svg",
      "answer": "The line is the share of points won in each month. Above the dotted line, the player won more than half of them." },
    { "ask": "How is the best partner chosen?", "at": ".mates h2",
      "answer": "It is the partner with whom the player wins the biggest share of points. Partners count once they have enough matches together." }
  ],
  "Matches": [
    { "ask": "How do I find a match?", "at": ".finds",
      "answer": "Choose a player to see only their matches, or use Choose a match to find one by name or month." },
    { "ask": "What is moving on the court?", "at": ".view",
      "answer": "Rallies plays the match again, point by point, with the score and who serves. The list changes game. Errors and Winners show where each one was hit, yellow for the team that won." },
    { "ask": "What separated the two teams?", "at": ".apart .chips, .apart h2",
      "answer": "Compare the errors, the winners or all the shots. The longer bar is the team that hit more of that shot." },
    { "ask": "How did each player do?", "at": ".four button",
      "answer": "Each player has their winners, errors, shots and the distance they ran. Choose one to open their page." }
  ],
  "Club": [
    { "ask": "Do I need an account?", "at": ".clubtop .next",
      "answer": "Everyone can look. To take a seat, open a game or write in the chat, you sign in, and nobody else can write in your name." },
    { "ask": "How do I join or open a game?", "at": ".opens:not(.ended) .courts, .opens .dark",
      "answer": "Choose a + to take a free seat, or open a game with a day and a place. You book the court with the club. After the game, the four of you can write the result here." },
    { "ask": "How do I add friends?", "at": ".pals, .clubtop .next",
      "answer": "With an account, choose the + and send your link. Who opens it and joins is your friend, and a green dot shows who is online. Only friends see it." },
    { "ask": "What are my free times for?", "at": ".week, .yours h2",
      "answer": "Mark when you can usually play. The site then suggests players who are free at the same times, first those who play the other side." },
    { "ask": "Who can read the chat?", "at": ".rooms",
      "answer": "Everyone reads the chat of the club. Each game has its own chat, only for its players. Do not write phone numbers or addresses." }
  ],
  "Coach": [
    { "ask": "What can I ask the coach?", "at": ".starts, .write form",
      "answer": "What to practise, who to play with, or how to beat an opponent. A new conversation starts with some questions to choose from." },
    { "ask": "How do I ask my own question?", "at": ".write form",
      "answer": "Write it here in your own words, with the name of the player, and choose the arrow to send it. The answer takes a few seconds." },
    { "ask": "How do training goals work?", "at": ".goals",
      "answer": "Ask the coach to save a goal, and it is here, only for you. With an account, it stays for the next time. To delete one, choose Delete and then confirm." },
    { "ask": "What stays here for the next time?", "at": "[data-part], .goals, .keep",
      "answer": "With an account, your conversations, your goals and the game plans you ask the coach to save. Only you see them. Open a conversation to continue it." },
    { "ask": "Can I trust the answers?", "at": ".write small",
      "answer": "The numbers come from the recorded matches, but the coach is an AI and can make mistakes. Under each answer you can open what it looked at." }
  ],
  "Results": [
    { "ask": "How do I save a result?", "at": ".up, .dropin h1",
      "answer": "Choose a photo or a PDF of the score sheet, or paste a photo you copied with Ctrl+V. An AI reads it, you check it, and you save it for everyone on the sheet or for one player." },
    { "ask": "What makes a good photo?", "at": ".paper",
      "answer": "The whole sheet, straight, in good light, with the names and the scores easy to read. If something was read wrong, correct it before you save." },
    { "ask": "Where are the saved results?", "at": ".tabs, .kept h2",
      "answer": "In this part of the page: tournaments, leagues and normal matches. Open one and choose a player. You can correct what you save in this visit, and your own when you sign in." },
    { "ask": "Do they change my statistics?", "at": ".kept .lead-in, .events",
      "answer": "No. A photo only has the score, so these results stay apart from the shots and the movement on the page of each player." }
  ],
  "Profile": [
    { "ask": "How do I choose my player?", "at": "#pb-me, .card",
      "answer": "Without an account, choose the button and find your name, and change it when you like. An account is always the same player, and nobody else can have it." },
    { "ask": "What is on my card?", "at": ".card",
      "answer": "Your place among the players, your side of the court, the points and matches you won, how much you run and your time at the net." },
    { "ask": "Where are my goals and my results?", "at": ".mine, .card",
      "answer": "Under the card, after you choose your player. From there you open the coach, your saved results and your page." },
    { "ask": "Can I change my name?", "at": "#pb-rename, .signed, .card",
      "answer": "Yes, until your account is a recorded player. Change my name is next to Sign out, and your card, games and friends stay with you." },
    { "ask": "Can I delete my account?", "at": ".signed, #pb-me",
      "answer": "Yes. With an account, Delete my account is next to Sign out, and the page asks before it deletes. Your email and what you wrote in the Club go with it." }
  ],
  "Points": [
    { "ask": "How do I win points?", "at": ".ways",
      "answer": "See the tour of a page to the end, open a game or take a seat in Club, or write the result of a game. With an account, the points come by themselves." },
    { "ask": "Who can see my points?", "at": ".purse",
      "answer": "Only you. There is no ranking, and the other players never see your points or your prizes." },
    { "ask": "What are the prizes?", "at": ".offers",
      "answer": "The offers of clubs and shops are only examples for now, and cannot be used. The new looks for your card in Profile are real, and yours for good." },
    { "ask": "Why did some points go away?", "at": ".did, .purse",
      "answer": "A prize uses points. If you cancel a game or leave your seat, the points of that game go back too." }
  ],
  "Welcome": [
    { "ask": "What do I get with an account?", "at": ".firsts",
      "answer": "You can join games and write in the Club, always in your own name, and your goals and results are waiting for you the next time." },
    { "ask": "Can I look without an account?", "at": ".look",
      "answer": "Yes. Choose Look around first. Every page is open to read, and you can create the account later with Join, in the menu." },
    { "ask": "What if I have no recorded matches?", "at": ".later",
      "answer": "You can already find people to play with, set goals and save your scores. These numbers come when your matches are recorded." }
  ],
  "About": [
    { "ask": "Where do I start?", "at": ".path button",
      "answer": "Create your account, or say who you are if you have one. Then the other pages open on you. Each line opens the page it is about." },
    { "ask": "What if I have no matches recorded?", "at": ".know",
      "answer": "You can already find games in Club and save scores in Results. The statistics come with your recorded matches." },
    { "ask": "Where do the numbers come from?", "at": "#how .trio",
      "answer": "Our code works out the statistics from the recorded shots. The coach only looks them up and explains them." },
    { "ask": "Who made PadelBuddy?", "at": ".duo",
      "answer": "Two Data Science students at NOVA IMS, both from Cascais, as the final project of their degree." }
  ]
};
