(function () {
  function norm(s) { return (s || '').replace(/\s+/g, ' ').trim().toLowerCase(); }

  function injectProfileActions() {
    const facultyCards = document.querySelectorAll('.people .person, .faculty-card, .person-card');
    facultyCards.forEach((card) => {
      const anchors = Array.from(card.querySelectorAll('a[href]'));
      const nonMail = anchors.filter((a) => !String(a.getAttribute('href')).startsWith('mailto:'));
      anchors.filter((a) => String(a.getAttribute('href')).startsWith('mailto:')).forEach((a) => a.remove());
      if (!nonMail.length) return;
      const primary = nonMail[0].cloneNode(true);
      nonMail.forEach((a) => a.remove());
      let actions = card.querySelector('.profile-actions');
      if (!actions) {
        actions = document.createElement('div');
        actions.className = 'profile-actions';
        card.appendChild(actions);
      } else {
        actions.innerHTML = '';
      }
      primary.textContent = 'profile';
      primary.className = 'profile-link-btn';
      primary.setAttribute('target', '_blank');
      primary.setAttribute('rel', 'noopener noreferrer');
      actions.appendChild(primary);
    });
  }

  function ensureProjectLinks() {
    const mapping = [
      { match: 'impact investing framework', href: 'project-impact-investing.html' },
      { match: 'beyond human fund managers', href: 'project-agentic-ai.html' }
    ];
    document.querySelectorAll('.research-project').forEach((card) => {
      const title = norm(card.querySelector('h3') && card.querySelector('h3').textContent);
      if (!title) return;
      if (card.querySelector('.project-inline-link, .project-details, .project-link, .go')) return;
      const found = mapping.find((item) => title.includes(item.match));
      if (!found) return;
      const a = document.createElement('a');
      a.href = found.href;
      a.className = 'project-inline-link';
      a.textContent = 'Project details ↗';
      card.appendChild(a);
    });
  }

  function cleanLeadershipText() {
    document.querySelectorAll('p, span, h2, h3').forEach((el) => {
      if (el.textContent && el.textContent.includes('Professor-in-Charge')) {
        el.textContent = el.textContent.replace('Professor-in-Charge, MOCCM', 'Head, MOCCM').replace('Professor-in-Charge', 'Head, MOCCM');
      }
      if (el.textContent && el.textContent.includes('Message from Professor-in-Charge')) {
        el.textContent = 'Message from Head, MOCCM';
      }
    });
  }

  function patchEventImages() {
    document.querySelectorAll('.slider-event-photo img').forEach((img) => {
      img.src = 'motilal_images/events/finnext-2026/finnext-01.webp';
      img.alt = 'Participants attending a symposium at MOCCM';
      img.onerror = function () {
        this.onerror = null;
        this.src = 'motilal_images/market_trends.jpg';
      };
    });

    document.querySelectorAll('.event-card').forEach((card) => {
      const title = norm(card.querySelector('h3') && card.querySelector('h3').textContent);
      if (!title) return;
      const content = card.querySelector('.event-card-content');
      let wrap = card.querySelector('.event-card-image');
      let img = wrap && wrap.querySelector('img');
      if (!wrap && (title.includes('from savings to security') || title.includes('icfmcf 2027'))) {
        wrap = document.createElement('div');
        wrap.className = 'event-card-image';
        img = document.createElement('img');
        wrap.appendChild(img);
        card.insertBefore(wrap, content || card.firstChild);
      }
      if (!img) return;
      if (title.includes('icfmcf 2027')) {
        img.src = 'motilal_images/events/finnext-2026/finnext-01.webp';
        img.alt = 'Conference audience at IIT Bombay';
      }
      if (title.includes('from savings to security')) {
        img.src = 'motilal_images/nse_bldg.webp';
        img.alt = 'Financial district visual for pension symposium';
      }
      img.onerror = function () {
        this.onerror = null;
        this.src = 'motilal_images/market_trends.jpg';
      };
    });
  }

  function formatNumber(value) {
    if (value === null || value === undefined || value === '') return '--';
    if (typeof value === 'number') {
      return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(value);
    }
    return String(value);
  }

  function normalizeQuotesPayload(data) {
    const result = { updated: data && (data.updated_at || data.updated || data.timestamp || data.as_of || null), quotes: {} };
    if (!data) return result;

    function adopt(key, raw) {
      if (!raw) return;
      if (typeof raw !== 'object') raw = { value: raw };
      result.quotes[key.toLowerCase()] = {
        value: raw.value ?? raw.last ?? raw.price ?? raw.close ?? raw.index,
        change: raw.change ?? raw.delta ?? raw.percent ?? raw.pct,
        time: raw.time ?? raw.updated_at ?? raw.updated ?? raw.timestamp ?? result.updated
      };
    }

    if (Array.isArray(data.quotes)) {
      data.quotes.forEach((q) => adopt(q.id || q.symbol || q.name, q));
      return result;
    }

    if (data.quotes && typeof data.quotes === 'object') {
      Object.entries(data.quotes).forEach(([k, v]) => adopt(k, v));
      return result;
    }

    Object.entries(data).forEach(([k, v]) => {
      if (['updated_at', 'updated', 'timestamp', 'as_of', 'enabled'].includes(k)) return;
      adopt(k, v);
    });
    return result;
  }

  function updateMarketPulse() {
    const root = document.querySelector('[data-market-pulse]');
    if (!root) return;
    const status = document.getElementById('market-status');
    fetch('assets/market-quotes.json?ts=' + Date.now(), { cache: 'no-store' })
      .then((r) => r.ok ? r.json() : Promise.reject(new Error('quotes unavailable')))
      .then((payload) => {
        const data = normalizeQuotesPayload(payload);
        let populated = 0;
        root.querySelectorAll('[data-quote]').forEach((tile) => {
          const key = String(tile.getAttribute('data-quote')).toLowerCase();
          const quote = data.quotes[key];
          const valueEl = tile.querySelector('[data-value]');
          const changeEl = tile.querySelector('[data-change]');
          const timeEl = tile.querySelector('[data-time]');
          tile.classList.remove('is-up', 'is-down');
          if (!quote || quote.value === undefined || quote.value === null || quote.value === '') {
            valueEl.textContent = '--';
            changeEl.textContent = 'Cached quote unavailable';
            if (timeEl) timeEl.hidden = true;
            return;
          }
          populated += 1;
          valueEl.textContent = formatNumber(quote.value);
          const changeText = quote.change !== undefined && quote.change !== null && quote.change !== '' ? String(quote.change) : 'Delayed quote';
          changeEl.textContent = changeText;
          if (/^-/.test(changeText)) tile.classList.add('is-down');
          else if (/\+/.test(changeText)) tile.classList.add('is-up');
          if (timeEl) {
            timeEl.hidden = !quote.time;
            if (quote.time) timeEl.textContent = 'Updated: ' + quote.time;
          }
        });
        if (status) {
          status.textContent = populated ? ('Delayed cached data · auto-refresh every 10 seconds' + (data.updated ? ' · ' + data.updated : '')) : 'No cached quotes found yet';
        }
      })
      .catch(() => {
        root.querySelectorAll('[data-value]').forEach((el) => { if (el.textContent.trim() === 'View quote') el.textContent = '--'; });
        root.querySelectorAll('[data-change]').forEach((el) => { if (/NSE|BSE|IX/.test(el.textContent)) el.textContent = 'Quote unavailable'; });
        if (status) status.textContent = 'Unable to read cached quotes';
      });
  }

  document.addEventListener('DOMContentLoaded', function () {
    cleanLeadershipText();
    injectProfileActions();


    updateMarketPulse();
    setInterval(updateMarketPulse, 10000);
  });
})();
