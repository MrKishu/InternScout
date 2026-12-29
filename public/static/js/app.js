const f = document.getElementById("f"),
    list = document.getElementById("list"),
    more = document.getElementById("more"),
    count = document.getElementById("count"),
    savedBtn = document.getElementById("saved"),
    ov = document.getElementById("ov");
let page = 1,
    savedOnly = false;
const TYPE = {
    internship: "Internship",
    fresher: "Fresher",
    entry_level: "Entry level",
    graduate: "Graduate"
};
const MODE = {
    remote: "Remote",
    hybrid: "Hybrid",
    onsite: "On-site"
};
const ELIG = {
    worldwide: "Open worldwide",
    india: "India applicants",
    selected_countries: "Selected countries only",
    work_auth_required: "Work authorisation required"
};
const ICONS = {
    pin: '<path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    cash: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/>',
    work: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2"/>',
    cap: '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V16c3 2.5 9 2.5 12 0v-4.5"/>',
    cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    mark: '<path d="M6 3h12v18l-6-4-6 4z"/>'
};

function icon(n) {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24");
    s.setAttribute("fill", "none");
    s.setAttribute("stroke", "currentColor");
    s.setAttribute("stroke-width", "2");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("class", "ico");
    s.innerHTML = ICONS[n];
    return s
} // ICONS is a constant, never user data
function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e
}

function httpUrl(u) {
    try {
        const x = new URL(u);
        return (x.protocol === "http:" || x.protocol === "https:") ? x.href : null
    } catch {
        return null
    }
}
const has = v => v !== null && v !== undefined && String(v).trim() !== "";

function fmtMoney(n, cur) {
    try {
        return new Intl.NumberFormat("en", {
            style: "currency",
            currency: cur,
            notation: "compact",
            minimumFractionDigits: 0,
            maximumFractionDigits: 1
        }).format(n)
    } catch {
        return null
    }
}

function salary(j) {
    if (!has(j.currency) || (!has(j.salary_min) && !has(j.salary_max))) return null;
    const a = has(j.salary_min) ? fmtMoney(j.salary_min, j.currency) : null,
        b = has(j.salary_max) ? fmtMoney(j.salary_max, j.currency) : null;
    if (a && b) return a === b ? a : `${a} to ${b}`;
    return a ? `From ${a}` : b ? `Up to ${b}` : null
}

function experience(j) {
    const a = j.experience_min,
        b = j.experience_max;
    if (has(a) && has(b)) return a === b ? `${a} years` : `${a} to ${b} years`;
    if (has(a) && a > 0) return `${a}+ years`;
    if (has(b)) return `Up to ${b} years`;
    return null
}

function place(j) {
    const loc = has(j.location_raw) ? j.location_raw.trim() : "",
        c = has(j.country) ? j.country.trim() : "";
    if (loc && c && !loc.toLowerCase().includes(c.toLowerCase())) return `${loc}, ${c}`;
    return loc || c || null
}

function fmtDate(v) {
    const d = new Date(v);
    return isNaN(d) ? null : d
}

function ago(d) {
    const days = Math.floor((Date.now() - d) / 864e5);
    if (days <= 0) return "Posted today";
    if (days === 1) return "Posted yesterday";
    if (days < 30) return `Posted ${days} days ago`;
    return "Posted " + d.toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric"
    })
}

function infoList(j) {
    const rows = [
        ["pin", place(j)],
        ["cash", salary(j)],
        ["work", experience(j)],
        ["cap", has(j.education) ? j.education : null],
        ["globe", ELIG[j.remote_eligibility] || null]
    ];
    const dl = has(j.deadline) && fmtDate(j.deadline);
    if (dl) rows.push(["cal", "Apply by " + dl.toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric"
    })]);
    const ul = el("ul", null, "info");
    rows.forEach(([i, t]) => {
        if (!t) return;
        const li = el("li");
        li.append(icon(i), el("span", t));
        ul.append(li)
    });
    return ul
}

function tags(j) {
    const t = el("div", null, "tags");
    if (TYPE[j.job_type]) t.append(el("span", TYPE[j.job_type], "tag type"));
    if (MODE[j.work_mode]) t.append(el("span", MODE[j.work_mode], "tag"));
    return t
}

// bookmarks: ids in localStorage
const BK = "internscout.saved";

function saved() {
    try {
        return JSON.parse(localStorage.getItem(BK)) || []
    } catch {
        return []
    }
}

function setSaved(a) {
    try {
        localStorage.setItem(BK, JSON.stringify(a))
    } catch {}
}

function card(j) {
    const d = el("article", null, "job"),
        top = el("div", null, "top");
    const logo = el("div", (j.company || "?").trim().charAt(0).toUpperCase(), "logo");
    logo.setAttribute("aria-hidden", "true");
    const bm = el("button", null, "bm");
    bm.type = "button";
    bm.append(icon("mark"));
    const on = () => saved().includes(j.id);
    const sync = () => {
        bm.setAttribute("aria-pressed", on());
        bm.setAttribute("aria-label", (on() ? "Remove bookmark: " : "Bookmark: ") + j.title)
    };
    sync();
    bm.addEventListener("click", () => {
        const s = saved();
        setSaved(on() ? s.filter(x => x !== j.id) : [...s, j.id]);
        sync();
        if (savedOnly && !on()) {
            d.remove();
            count.textContent = `${saved().length} saved jobs`
        }
    });
    top.append(logo, el("div", j.company, "co"), bm);
    d.append(top, el("h2", j.title), tags(j), infoList(j));
    if (has(j.summary)) {
        const s = el("p", j.summary.trim() + (j.summary_truncated ? "..." : ""), "sum");
        d.append(s);
        if (j.summary_truncated) {
            const r = el("button", "Read more", "more");
            r.type = "button";
            r.addEventListener("click", () => overview(j.id));
            d.append(r)
        }
    }
    const foot = el("div", null, "foot"),
        pd = has(j.original_posted_at) && fmtDate(j.original_posted_at);
    if (pd) {
        const p = el("span", ago(pd), "posted");
        p.title = pd.toLocaleString("en");
        foot.append(p)
    }
    const b = el("div", null, "btns"),
        ob = el("button", "View overview", "ov");
    ob.type = "button";
    ob.addEventListener("click", () => overview(j.id));
    b.append(ob);
    const u = httpUrl(j.apply_url);
    if (u) {
        const a = el("a", "Apply", "apply");
        a.href = u;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        b.append(a)
    }
    foot.append(b);
    d.append(foot);
    return d
}

async function overview(id) {
    ov.replaceChildren(el("p", "Loading..."));
    ov.showModal();
    try {
        const r = await fetch("/api/jobs/" + id);
        if (!r.ok) throw 0;
        const j = await r.json();
        const c = el("button", "Close", "ov");
        c.type = "button";
        c.addEventListener("click", () => ov.close());
        const btns = el("div", null, "dbtn"),
            u = httpUrl(j.apply_url),
            s = httpUrl(j.source_url);
        if (u) {
            const a = el("a", "Apply", "apply");
            a.href = u;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            btns.append(a)
        }
        if (s && s !== u) {
            const a = el("a", "Original posting", "ov");
            a.href = s;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            btns.append(a)
        }
        btns.append(c);
        ov.replaceChildren(el("h2", j.title), el("div", j.company, "co"), tags(j), infoList(j),
            ...(has(j.description) ? [el("div", j.description, "desc")] : []), btns);
    } catch {
        ov.replaceChildren(el("p", "Could not load this job."));
        const c = el("button", "Close", "ov");
        c.type = "button";
        c.addEventListener("click", () => ov.close());
        ov.append(c)
    }
}
ov.addEventListener("click", e => {
    if (e.target === ov) ov.close()
});

function skeletons() {
    list.replaceChildren(...Array.from({
        length: 10
    }, () => el("div", null, "skel")))
}
async function load(reset) {
    if (reset) {
        page = 1;
        skeletons()
    }
    try {
        if (savedOnly) {
            const ids = saved();
            more.hidden = true;
            const res = await Promise.all(ids.map(i => fetch("/api/jobs/" + i).then(r => r.ok ? r.json() : null).catch(() => null)));
            const jobs = res.filter(Boolean);
            list.replaceChildren(...jobs.map(card));
            count.textContent = `${jobs.length} saved jobs`;
            if (!jobs.length) list.append(el("p", "No saved jobs yet. Use the bookmark icon on a card."));
            return
        }
        const qs = new URLSearchParams(new FormData(f));
        qs.set("page", page);
        for (const [k, v] of [...qs])
            if (!v) qs.delete(k);
        const r = await fetch("/api/jobs?" + qs);
        if (!r.ok) throw 0;
        const d = await r.json();
        if (reset) list.replaceChildren();
        d.jobs.forEach(j => list.append(card(j)));
        count.textContent = `${d.total} opportunities`;
        if (!d.jobs.length && reset) list.append(el("p", "No jobs match. Try fewer filters."));
        more.hidden = page * d.size >= d.total;
    } catch {
        list.replaceChildren(el("p", "Could not load jobs. Please try again."))
    }
}
f.addEventListener("submit", e => {
    e.preventDefault();
    savedOnly = false;
    savedBtn.setAttribute("aria-pressed", "false");
    load(true)
});
savedBtn.addEventListener("click", () => {
    savedOnly = !savedOnly;
    savedBtn.setAttribute("aria-pressed", savedOnly);
    load(true)
});
more.addEventListener("click", () => {
    page++;
    load(false)
});
load(true);

/* Basic Browser Inspection Restrictions */

(function () {
    "use strict";

    // Disable right-click context menu
    document.addEventListener("contextmenu", function (event) {
        event.preventDefault();
    });

    // Block common inspection shortcuts
    document.addEventListener("keydown", function (event) {
        const key = event.key.toUpperCase();

        // F12
        if (key === "F12") {
            event.preventDefault();
            event.stopPropagation();
            return false;
        }

        // Ctrl + Shift + I
        if (event.ctrlKey && event.shiftKey && key === "I") {
            event.preventDefault();
            event.stopPropagation();
            return false;
        }

        // Ctrl + Shift + J
        if (event.ctrlKey && event.shiftKey && key === "J") {
            event.preventDefault();
            event.stopPropagation();
            return false;
        }

        // Ctrl + Shift + C
        if (event.ctrlKey && event.shiftKey && key === "C") {
            event.preventDefault();
            event.stopPropagation();
            return false;
        }

        // Ctrl + U
        if (event.ctrlKey && key === "U") {
            event.preventDefault();
            event.stopPropagation();
            return false;
        }
    }, true);

})();
