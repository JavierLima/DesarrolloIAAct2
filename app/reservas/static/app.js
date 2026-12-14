// Comportamiento de la página sin JavaScript en línea (la CSP solo permite scripts de este sitio).
document.addEventListener("submit", function (evento) {
  var mensaje = evento.target.getAttribute("data-confirmar");
  if (mensaje && !window.confirm(mensaje)) {
    evento.preventDefault();
  }
});

document.addEventListener("change", function (evento) {
  if (evento.target.hasAttribute("data-autoenviar")) {
    evento.target.form.submit();
  }
});
