// asciinema-player 3.19.0 is vendored in assets/vendor/asciinema-player.
let terminalPlayers = [];

document$.subscribe(() => {
  terminalPlayers.forEach((player) => player.dispose());
  terminalPlayers = [];

  document.querySelectorAll(".terminal-recording").forEach((element) => {
    if (typeof AsciinemaPlayer === "undefined") {
      console.error("Could not load the terminal recording player.");
      return;
    }

    element.replaceChildren();
    const player = AsciinemaPlayer.create(element.dataset.recording, element, {
      idleTimeLimit: 1,
      preload: true,
    });
    player.addEventListener("error", ({ name, message }) => {
      console.error(`Terminal recording failed: ${name}: ${message}`);
      const error = document.createElement("p");
      error.textContent = "Terminal recording unavailable. Use the command below instead.";
      element.append(error);
    });
    terminalPlayers.push(player);
  });
});
