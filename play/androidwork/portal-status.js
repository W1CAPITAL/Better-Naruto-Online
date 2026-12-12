// Only return fixed states. Never pass document text, form values or account data to the UI.
(function () {
  if (window.top !== window || document.readyState === 'loading') return 'waiting';
  function visible(el) {
    return !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  }
  var items = document.querySelectorAll('a,button,[role="button"],.logout,#logout,.signout');
  for (var i = 0; i < items.length && i < 300; i++) {
    var node = items[i];
    if (visible(node) && (node.matches('.logout,#logout,.signout,a[href*="logout"],a[href*="signout"]') ||
        /^(sair|desconectar|logout|log out|sign out|trocar conta)$/i.test(node.textContent.trim()))) return 'signed';
  }
  var frame = document.querySelector('iframe[src*="naruto-pt.oasgames.com/"]');
  if (visible(frame) && new URL(frame.src,location.href).hostname === 'naruto-pt.oasgames.com') return 'server';
  if (location.hostname === 'naruto-pt.oasgames.com' && location.pathname === '/main.html') return 'server';
  return visible(document.querySelector('input[type=password]')) ? 'form' : 'waiting';
})()
