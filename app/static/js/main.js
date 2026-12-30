/* Medicine Finder — Light/Dark Theme Toggle, Scroll Animations & Flexible Controls */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Light / Dark Theme Switcher with Smooth Transition
    const root = document.documentElement;
    const themeToggle = document.querySelector("[data-theme-toggle]");
    const themeLabel = document.querySelector("[data-theme-label]");

    const syncThemeUI = (theme) => {
        root.setAttribute("data-theme", theme);
        if (themeLabel) {
            themeLabel.textContent = theme === "dark" ? "Light" : "Dark";
        }
        if (themeToggle) {
            themeToggle.setAttribute(
                "aria-label",
                theme === "dark" ? "Switch to light theme" : "Switch to dark theme"
            );
        }
    };

    const initialTheme = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
    syncThemeUI(initialTheme);

    if (themeToggle) {
        themeToggle.addEventListener("click", () => {
            const current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
            const nextTheme = current === "dark" ? "light" : "dark";

            document.body.classList.add("theme-transition");
            syncThemeUI(nextTheme);
            try {
                localStorage.setItem("mf-theme", nextTheme);
            } catch (_err) {
                // Ignore storage restriction
            }
            window.setTimeout(() => {
                document.body.classList.remove("theme-transition");
            }, 380);
        });
    }

    // 2. Mobile Navigation Drawer
    const navToggle = document.querySelector("[data-nav-toggle]");
    const navMenu = document.querySelector("[data-nav-menu]");

    if (navToggle && navMenu) {
        navToggle.addEventListener("click", () => {
            const isOpen = navMenu.classList.toggle("open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });
    }

    // 3. Animated Alert Dismissal
    document.querySelectorAll(".alert-close").forEach((button) => {
        button.addEventListener("click", () => {
            const alert = button.closest(".alert");
            if (!alert) return;
            alert.classList.add("is-dismissing");
            window.setTimeout(() => alert.remove(), 220);
        });
    });

    // 4. Scroll Progress Bar, Header Elevation, Parallax Orbs & Back-to-Top
    const progressBar = document.querySelector("[data-scroll-progress]");
    const siteHeader = document.querySelector("[data-site-header]");
    const scrollTopBtn = document.querySelector("[data-scroll-top]");
    const parallaxOrbs = Array.from(document.querySelectorAll(".ambient-orb"));
    let scrollTicking = false;

    const updateScrollUI = () => {
        const scrollY = window.scrollY || window.pageYOffset;
        const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
        const ratio = maxScroll > 0 ? Math.min(1, Math.max(0, scrollY / maxScroll)) : 0;

        if (progressBar) {
            progressBar.style.transform = `scaleX(${ratio})`;
        }
        if (siteHeader) {
            siteHeader.classList.toggle("is-scrolled", scrollY > 12);
        }
        if (scrollTopBtn) {
            scrollTopBtn.classList.toggle("is-visible", scrollY > 220);
        }
        parallaxOrbs.forEach((orb, idx) => {
            const speed = (idx + 1) * 0.04;
            orb.style.marginTop = `${Math.round(scrollY * speed)}px`;
        });
        scrollTicking = false;
    };

    window.addEventListener(
        "scroll",
        () => {
            if (!scrollTicking) {
                window.requestAnimationFrame(updateScrollUI);
                scrollTicking = true;
            }
        },
        { passive: true }
    );
    updateScrollUI();

    if (scrollTopBtn) {
        scrollTopBtn.addEventListener("click", () => {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    // 5. Scroll-Triggered Reveal Animations & KPI Count-Up
    const animateCounter = (el) => {
        if (el.dataset.counted === "true") return;
        el.dataset.counted = "true";

        const target = parseInt(el.textContent.trim(), 10);
        if (Number.isNaN(target) || target <= 0) return;

        const duration = 700;
        const start = performance.now();

        const step = (now) => {
            const progress = Math.min(1, (now - start) / duration);
            const eased = 1 - Math.pow(1 - progress, 3);
            el.textContent = String(Math.round(target * eased));
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                el.textContent = String(target);
            }
        };

        el.textContent = "0";
        window.requestAnimationFrame(step);
    };

    const revealTargets = [];
    document
        .querySelectorAll(".detail-hero, .auth-card, .error-card")
        .forEach((el, idx) => {
            el.style.setProperty("--reveal-delay", `${Math.min(idx * 50, 150)}ms`);
            revealTargets.push(el);
        });

    document.querySelectorAll(".stats-grid .stat-card, .alternatives-grid .alt-card").forEach((el, idx) => {
        el.style.setProperty("--reveal-delay", `${Math.min(idx * 50, 200)}ms`);
        revealTargets.push(el);
    });

    const isInOrAboveViewport = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.top < (window.innerHeight || document.documentElement.clientHeight);
    };

    const revealElement = (el) => {
        el.classList.add("is-visible");
        el.querySelectorAll("[data-count-up]").forEach(animateCounter);
        if (el.hasAttribute("data-count-up")) {
            animateCounter(el);
        }
    };

    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(
            (entries, obs) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;
                    revealElement(entry.target);
                    obs.unobserve(entry.target);
                });
            },
            { threshold: 0, rootMargin: "0px" }
        );

        revealTargets.forEach((el) => {
            if (isInOrAboveViewport(el)) {
                revealElement(el);
            } else {
                el.classList.add("reveal");
                observer.observe(el);
            }
        });
    } else {
        revealTargets.forEach(revealElement);
    }

    // Ensure any KPI counters outside revealTargets still animate
    document.querySelectorAll("[data-count-up]").forEach((el) => {
        if (isInOrAboveViewport(el)) {
            animateCounter(el);
        }
    });

    // 6. Flexible Live Table Filter
    document.querySelectorAll("[data-table-filter]").forEach((input) => {
        const selector = input.getAttribute("data-table-filter");
        const table = selector ? document.querySelector(selector) : null;
        if (!table) return;

        const rows = Array.from(table.querySelectorAll("tbody tr"));
        input.addEventListener("input", () => {
            const term = input.value.trim().toLowerCase();
            rows.forEach((row) => {
                const text = row.textContent.toLowerCase();
                row.style.display = !term || text.includes(term) ? "" : "none";
            });
        });
    });

    // 7. Flexible Table Density Toggle
    document.querySelectorAll("[data-density-toggle]").forEach((btn) => {
        const selector = btn.getAttribute("data-density-toggle");
        const table = selector ? document.querySelector(selector) : null;
        if (!table) return;

        const applyDensity = (compact) => {
            table.classList.toggle("table-compact", compact);
            btn.classList.toggle("is-active", compact);
            btn.setAttribute("aria-pressed", String(compact));
            btn.textContent = compact ? "Comfortable View" : "Compact View";
        };

        try {
            const saved = localStorage.getItem("mf-table-compact") === "true";
            applyDensity(saved);
        } catch (_err) {
            applyDensity(false);
        }

        btn.addEventListener("click", () => {
            const nextCompact = !table.classList.contains("table-compact");
            applyDensity(nextCompact);
            try {
                localStorage.setItem("mf-table-compact", String(nextCompact));
            } catch (_err) {
                // Ignore storage restriction
            }
        });
    });
});
