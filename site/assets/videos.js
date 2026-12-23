// Shows the videos listed in this page's videos.json, newest first.
// .github/workflows/site.yml keeps that file up to date from the YouTube channel.
fetch('videos.json').then(r => r.json()).then(list => {
  if (!list.length) return;
  const box = document.querySelector('.videos');
  box.replaceChildren(...list.map(v => {
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'thumb';
    b.setAttribute('aria-label', 'Play: ' + v.title);
    b.style.backgroundImage = `url(https://i.ytimg.com/vi/${encodeURIComponent(v.id)}/hqdefault.jpg)`;
    b.onclick = () => {
      const f = document.createElement('iframe');
      f.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.id)}?autoplay=1&rel=0`;
      f.title = v.title;
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      b.replaceWith(Object.assign(document.createElement('div'), { className: 'thumb play' }));
      li.firstChild.append(f);
    };
    const h = document.createElement('h3');
    h.textContent = v.title;
    li.append(b, h);
    return li;
  }));
  box.hidden = false;
  document.querySelector('.soon').remove();
}).catch(() => {});
