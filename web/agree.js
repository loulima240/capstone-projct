// The page that asks a person to accept the terms before they enter (pages/agree.py). The box is the same one
// of the window to create an account (account.js).
function render(root, data, on) {
  const contact = `<a href="mailto:${esc(data.contact)}">${esc(data.contact)}</a>`;
  root.innerHTML = `<div class="pb agree"><div class="logo"><i></i>PadelBuddy</div>
    <form><h1>${data.known ? "One thing<br>before you enter" : "Last step to<br>your account"}</h1>
      <p>${data.known ? "PadelBuddy now has terms of use. Read them, and accept them to go on using your account." : "Read these two pages, and accept the terms. Your account is created after that."}</p>
      ${agreeBox}
      <div class="does"><button class="lime">${data.known ? "Accept and enter" : "Create account"}</button><button type="button" class="next">Not now</button></div>
      <small>${data.known ? `With Not now you are signed out, and your account stays as it is. If you want us to delete it, write to ${contact}.` : "With Not now, no account is created. You can still look around."}</small></form></div>`;
  root.querySelector("form").onsubmit = (e) => { e.preventDefault(); on.act({ agree: e.target.elements.agree.value }); };
  root.querySelector(".next").onclick = () => on.act({ agree: "no" });
}
