// The tours, one for each of the five things that someone new comes here to do. help.js opens them on the
// page they are about. `goal` is what the person wants to do and `about` says it in a few words. The steps
// are like the questions of help_questions.js, with a title, a short text and the part of the page. `button`
// is what the person does at the end, and `press` is the part of the page that this button chooses for them.
// It is written as JSON too, so that tests/test_help.py can read it.
const TOURS = {
  "Club": {
    "goal": "Find a game", "about": "Take a free seat, or open your own game.",
    "button": "Open a game", "press": ".youin [data-open]",
    "steps": [
      { "ask": "Look for a free seat", "at": ".nextup .lying",
        "answer": "Each court is a game for four, and a + is a free seat. Choose the + on the side where you like to play." },
      { "ask": "Say when you can play", "at": ".week, .yours h2",
        "answer": "With an account, you mark your usual times here. The site then shows who is free when you are." },
      { "ask": "Bring your friends", "at": ".pals, .bringin h2, .youin .next",
        "answer": "With an account, you can send your friends a link. When they join, you see who is online and plan the next game together." },
      { "ask": "Your turn: open a game", "at": ".youin [data-open]",
        "answer": "Choose the day, the place and your side, and the others can join you. You book the court with the club, as always. New here? You create your account on the way." }
    ]
  },
  "Coach": {
    "goal": "Know what to practise", "about": "Ask the coach, and keep a goal.",
    "button": "Write my question", "press": "#pb-ask",
    "steps": [
      { "ask": "Start with a ready question", "at": ".starts, .write form",
        "answer": "When a conversation is new, you find some questions here. Choose one to see how the coach answers." },
      { "ask": "Check where the answer comes from", "at": ".write small",
        "answer": "Under an answer about the matches, you can open what the coach looked at. It is an AI and can make mistakes, so have a look for yourself." },
      { "ask": "Keep a goal", "at": ".goals",
        "answer": "Your first goal can start today, even before your first match here. Tell the coach what you want to do better, ask it to save the goal, and it stays in this list." },
      { "ask": "Your turn: ask something", "at": ".write form",
        "answer": "Write as you would to a person, such as: save a goal for me, win more points at the net." }
    ]
  },
  "Results": {
    "goal": "Save my scores", "about": "From a photo of the score sheet.",
    "button": "Choose a photo", "press": ".up",
    "steps": [
      { "ask": "Take a photo of the score", "at": ".paper",
        "answer": "It can be a score sheet, a scoreboard or a tournament draw. The names and the scores have to be easy to read." },
      { "ask": "Check what was read", "at": ".dropin h1",
        "answer": "An AI reads the names and the scores, and they appear on this page. You can correct anything, and you decide what is saved." },
      { "ask": "Find your history", "at": ".tabs, .kept h2",
        "answer": "What you save stays here, in tournaments, leagues and normal matches. Everyone can see it. With an account, you can correct your matches at any time." },
      { "ask": "Your turn: choose a photo", "at": ".up, .dropin h1",
        "answer": "Any match counts, even an old one. Your next match is a good one to start with too, and this page is always in the menu." }
    ]
  },
  "Players": {
    "goal": "See how someone plays", "about": "Their best shots and best partner.",
    "button": "Choose a player", "press": "#pb-player",
    "steps": [
      { "ask": "See where they hit the ball", "at": ".view",
        "answer": "The brighter the court, the more shots were hit there. Choose Winners or Errors to see only those." },
      { "ask": "Find the next shot to improve", "at": ".shots .row",
        "answer": "Each bar is how often a shot ends in an error. The ones that go past the upright line, the average, are where this player has most to gain." },
      { "ask": "See who they win with", "at": ".mates h2",
        "answer": "At the end of the page are the partners, and the one with whom this player wins the most points." },
      { "ask": "Your turn: choose a player", "at": "#pb-player",
        "answer": "Open anyone you want to know better. This is also what your own page looks like when your matches are recorded." }
    ]
  },
  "Matches": {
    "goal": "Relive a match", "about": "The rallies, and what made the difference.",
    "button": "Choose a player", "press": "#pb-of",
    "steps": [
      { "ask": "See it on the court", "at": ".view",
        "answer": "Rallies plays the match again, point by point. Errors and Winners show where each one was hit. You can drag the court to turn it." },
      { "ask": "Find what made the difference", "at": ".apart .chips, .apart h2",
        "answer": "Compare the errors, the winners or all the shots of the two teams. The longer bar is the team that hit more of that shot." },
      { "ask": "Meet the four players", "at": ".four button",
        "answer": "Here is how each one played, with their winners, errors and the distance they ran. Choose one to open their page." },
      { "ask": "Your turn: find a match", "at": ".finds",
        "answer": "Choose a player to see only their matches, or find one by name or month. Your own matches join these when they are recorded." }
    ]
  }
};
