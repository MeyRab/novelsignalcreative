// Product search over the day folders, and #december-22-2026 links that open a folder.
{
  const input = document.getElementById('find');
  const days = [...document.querySelectorAll('.day')];
  if (input) input.addEventListener('input', () => {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    let hits = 0;
    for (const day of days) {
      let any = 0;
      for (const li of day.querySelectorAll('li')) {
        const ok = words.every(w => li.dataset.find.includes(w));
        li.hidden = !ok;
        any += ok;
      }
      day.hidden = !any;
      day.open = words.length > 0 && any > 0;
      hits += any;
    }
    document.getElementById('none').hidden = hits > 0;
  });
  const jump = () => { const d = document.getElementById(location.hash.slice(1)); if (d && d.matches('.day')) d.open = true; };
  addEventListener('hashchange', jump);
  jump();
}
