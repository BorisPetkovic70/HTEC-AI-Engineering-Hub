// Our own script. Everything else comes from htmx.

// If the server can't be reached, htmx gets no answer and a click would do nothing.
// Open the address normally instead, so that the browser shows its own error page.
document.addEventListener("htmx:sendError", (event) => {
  window.location.href = event.detail.pathInfo.finalRequestPath;
});
