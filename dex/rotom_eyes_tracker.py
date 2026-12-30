"""
Leichtgewichtige `st.components.v2`-Komponente für:
1. Echtes Echtzeit-Maus-Tracking der Rotom-Augen + Pupillen-Reaktion auf Pokémon-Kacheln (Neugier & Shiny-Glanz)
2. Spontane Eigenleben-Micro-Animationen im Leerlauf (Zwinkern, neugieriges Neigen, Wippen)
3. Typewriter-Effekt für Rotoms helle Pokémon-Sprechblase + synchron animierter Rotom-Mund beim Reden
4. Klick-Erkennung auf Rotoms Augen (> < Schreck-Reaktion + Special-Kommentare)
5. Leertaste = +1 Encounter im Tab "Aktive Hunts"
6. 0ms Rotom-Kommentar beim Aufklappen von Filter/Einstellungen
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import streamlit as st

_RIG_DIR = Path(__file__).resolve().parent.parent / "data" / "rotom_rig"


def _load_rotom_anim_uris() -> dict[str, str]:
    assets: dict[str, str] = {}
    for variant in ("normal", "shiny"):
        wp = _RIG_DIR / f"{variant}_anim.webp"
        if wp.exists():
            b64 = base64.b64encode(wp.read_bytes()).decode("ascii")
            assets[variant] = f"data:image/webp;base64,{b64}"
        else:
            assets[variant] = ""
    mp = _RIG_DIR / "missingno.png"
    assets["missingno"] = (
        f"data:image/png;base64,{base64.b64encode(mp.read_bytes()).decode('ascii')}"
        if mp.exists() else ""
    )
    return assets


TRACKER_CSS = ":host { display: none !important; width: 0; height: 0; overflow: hidden; }"

TRACKER_JS = r"""
export default function(component) {
    const { data, setTriggerValue } = component;

    window.__rotomEyePokeTrigger = () => {
        try { setTriggerValue('poke', Date.now()); } catch (e) {}
    };
    window.__rotomSpaceTrigger = (hid) => {
        try { setTriggerValue('space_inc', { hid, t: Date.now() }); } catch (e) {}
    };
    window.__rotomCmdkNavTrigger = (payload) => {
        try { setTriggerValue('cmdk_nav', Object.assign({}, payload, { t: Date.now() })); } catch (e) {}
    };

    const cfg = data || {};
    if (cfg.appleTouchIcon && !document.getElementById('rdx-pwa-apple-icon')) {
        const iconLink = document.createElement('link');
        iconLink.id = 'rdx-pwa-apple-icon';
        iconLink.rel = 'apple-touch-icon';
        iconLink.href = cfg.appleTouchIcon;
        document.head.appendChild(iconLink);
        const capMeta = document.createElement('meta');
        capMeta.name = 'apple-mobile-web-app-capable';
        capMeta.content = 'yes';
        document.head.appendChild(capMeta);
        const titleMeta = document.createElement('meta');
        titleMeta.name = 'apple-mobile-web-app-title';
        titleMeta.content = 'Rotom Dex';
        document.head.appendChild(titleMeta);
        const themeMeta = document.createElement('meta');
        themeMeta.name = 'theme-color';
        themeMeta.content = '#000000';
        document.head.appendChild(themeMeta);
        const sbMeta = document.createElement('meta');
        sbMeta.name = 'apple-mobile-web-app-status-bar-style';
        sbMeta.content = 'black-translucent';
        document.head.appendChild(sbMeta);
    }
    window.__rotomSpaceHuntId = cfg.spaceHuntId || '';
    window.__rotomShowNotes = cfg.showNotes !== false;
    window.__rotomActiveTab = cfg.activeTab || 'dex';
    window.__rotomIdleChats = cfg.idleChats || {};
    window.__rotomIdleMinMs = typeof cfg.idleMinMs === 'number' ? cfg.idleMinMs : 150000;
    window.__rotomIdleMaxMs = typeof cfg.idleMaxMs === 'number' ? cfg.idleMaxMs : 240000;
    if (Array.isArray(cfg.quickSearchIndex) && cfg.quickSearchIndex.length) {
        window.__rotomQuickIdx = cfg.quickSearchIndex;
    }
    if (cfg.quickSearchBundle && typeof cfg.quickSearchBundle === 'object') {
        window.__rotomQuickBundle = cfg.quickSearchBundle;
    }

    const sSeq = typeof cfg.scrollTopSeq === 'number' ? cfg.scrollTopSeq : 0;
    if (sSeq > 0 && sSeq !== (window.__rotomLastTopSeq || 0)) {
        window.__rotomLastTopSeq = sSeq;
        const doTop = () => {
            try { window.scrollTo({ top: 0, behavior: 'smooth' }); } catch (_) {}
            try { document.documentElement.scrollTop = 0; document.body.scrollTop = 0; } catch (_) {}
            document.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], section.main, .stMain').forEach((sc) => {
                try { sc.scrollTo({ top: 0, behavior: 'smooth' }); } catch (_) { sc.scrollTop = 0; }
            });
        };
        requestAnimationFrame(() => setTimeout(doTop, 30));
        setTimeout(doTop, 180);
        setTimeout(doTop, 360);
    }

    const spAnim = cfg.specialAnim || null;
    if (spAnim && spAnim.seq && spAnim.seq !== (window.__rotomLastSpecialSeq || 0)) {
        window.__rotomLastSpecialSeq = spAnim.seq;
        const runSp = () => {
            if (typeof window.__rotomPlaySpecialAnim === 'function') {
                window.__rotomPlaySpecialAnim(spAnim.kind, spAnim.msg || '', !!spAnim.demoWake, !!spAnim.silent);
            }
        };
        requestAnimationFrame(() => setTimeout(runSp, 140));
    }

    // Random Ditto Easter Egg 60-second auto-revert timer
    if (window.__rotomDittoTimer) {
        clearTimeout(window.__rotomDittoTimer);
        window.__rotomDittoTimer = null;
    }
    const dMs = typeof cfg.dittoRevertMs === 'number' ? cfg.dittoRevertMs : 0;
    if (dMs > 0) {
        window.__rotomDittoTimer = setTimeout(() => {
            window.__rotomDittoTimer = null;
            try { setTriggerValue('ditto_end', Date.now()); } catch (e) {}
        }, dMs);
    }

    if (window.__rotomEyeTrackerActive) {
        return;
    }
    window.__rotomEyeTrackerActive = true;

    let mouseX = window.innerWidth / 2;
    let mouseY = window.innerHeight / 2;
    let lastMoveTs = 0;
    let rafId = 0;
    let talkStopTimer = 0;
    let lastActivityTs = Date.now();
    let isSleeping = false;
    let sleepDemoTimer = null;
    let sleepMurmurTimer = null;
    let fxCleanupTimer = null;
    let freeFlightRaf = null;

    function setMouthTalking(active) {
        document.querySelectorAll('.rotom-eyes-center').forEach((el) => {
            if (active) el.classList.add('is-talking');
            else el.classList.remove('is-talking');
        });
    }

    // Unified Speech Bubble Renderer in document.body (100% outside React VDOM -> zero phantom text leaks!)
    let activeBubbleTimer = 0;
    let activeTypeTimer = 0;
    let activeTypeRaf = 0;

    function dismissDexSyncVeil(expectedTs) {
        const veil = document.getElementById('rotom-js-elec-veil');
        if (!veil || veil.dataset.fading === '1') return;
        const curTs = window.__rotomInstantSyncTs || 0;
        if (expectedTs && curTs !== expectedTs) return;
        const elapsed = Date.now() - curTs;
        const waitMs = Math.max(0, 240 - elapsed);
        const startFade = () => {
            const live = document.getElementById('rotom-js-elec-veil');
            if (!live || live.dataset.fading === '1') return;
            if ((window.__rotomInstantSyncTs || 0) !== curTs) return;
            live.dataset.fading = '1';
            live.classList.add('is-fading-out');
            setTimeout(() => {
                if (live.parentNode && live.dataset.fading === '1') live.remove();
            }, 260);
        };
        if (waitMs > 0) setTimeout(startFade, waitMs);
        else startFade();
    }

    function spawnInstantDexSyncVeil() {
        const prevV = document.getElementById('rotom-js-elec-veil');
        if (prevV) prevV.remove();
        const myTs = Date.now();
        window.__rotomInstantSyncTs = myTs;
        const veil = document.createElement('div');
        veil.id = 'rotom-js-elec-veil';
        veil.className = 'rotom-elec-veil is-pkb-sync';
        veil.setAttribute('aria-hidden', 'true');
        veil.innerHTML =
            '<svg class="pkb-static-sync" viewBox="0 0 150 150" width="128" height="128" fill="none">' +
            '<defs>' +
            '<radialGradient id="pkbRedStatic" cx="38%" cy="32%" r="68%">' +
            '<stop offset="0%" stop-color="#ff5c5c"/><stop offset="52%" stop-color="#dc2626"/><stop offset="100%" stop-color="#7f1d1d"/>' +
            '</radialGradient>' +
            '<radialGradient id="pkbWhiteStatic" cx="42%" cy="38%" r="70%">' +
            '<stop offset="0%" stop-color="#ffffff"/><stop offset="68%" stop-color="#e2e8f0"/><stop offset="100%" stop-color="#94a3b8"/>' +
            '</radialGradient>' +
            '</defs>' +
            '<path d="M12 75 A63 63 0 0 1 138 75 Z" fill="url(#pkbRedStatic)" stroke="#0f172a" stroke-width="5.5"/>' +
            '<path d="M12 75 A63 63 0 0 0 138 75 Z" fill="url(#pkbWhiteStatic)" stroke="#0f172a" stroke-width="5.5"/>' +
            '<ellipse cx="52" cy="42" rx="18" ry="9" transform="rotate(-24 52 42)" fill="rgba(255,255,255,0.42)"/>' +
            '<ellipse cx="38" cy="54" rx="5" ry="3.5" transform="rotate(-24 38 54)" fill="rgba(255,255,255,0.36)"/>' +
            '<path d="M12 69 H138 V81 H12 Z" fill="#0f172a"/>' +
            '<circle cx="75" cy="75" r="22" fill="#0f172a"/>' +
            '<circle cx="75" cy="75" r="15" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2"/>' +
            '<circle cx="75" cy="75" r="9.5" fill="none" stroke="#94a3b8" stroke-width="1.6"/>' +
            '</svg>' +
            '<div class="rotom-tab-curtain-lbl" style="color:#fca5a5;">LIVING DEX</div>';
        document.body.appendChild(veil);
        // Safety fallback in case a filter yields 0 hits without re-mounting the grid component
        setTimeout(() => dismissDexSyncVeil(myTs), 1800);
    }

    function cancelActiveSpeechBubble() {
        clearTimeout(activeBubbleTimer);
        clearTimeout(activeTypeTimer);
        if (activeTypeRaf) { cancelAnimationFrame(activeTypeRaf); activeTypeRaf = 0; }
        clearTimeout(talkStopTimer);
        setMouthTalking(false);
        const old = document.getElementById('rotom-js-speech-bubble');
        if (old) old.remove();
    }

    function showRotomBubble(msg, delayCls) {
        if (!msg) return;
        const dCls = (delayCls || '').trim();
        const isSleepSound = dCls === 'sleep-murmur';
        if (isSleeping && !isSleepSound) return;

        cancelActiveSpeechBubble();

        if (window.__rotomIsOut) return;

        window.__rotomJsSeq = (window.__rotomJsSeq || 0) + 1;
        const animCls = (window.__rotomJsSeq % 2 === 1) ? 'anim-a' : 'anim-b';

        const el = document.createElement('div');
        el.id = 'rotom-js-speech-bubble';
        el.className = 'rotom-speech-bubble ' + animCls + (dCls ? (' ' + dCls) : '');
        el.setAttribute('aria-live', 'polite');
        const _dEye = document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes, div[data-testid="stDialog"] .rotom-ditto-eyes');
        const _mEye = document.querySelector('#rotom-body-topbar-portal .rotom-missingno-eyes, div[data-testid="stDialog"] .rotom-missingno-eyes');
        const _spkTag = isSleepSound
            ? 'ROTOM · ZZZ…'
            : (_mEye ? 'ERR0R · #0000' : (_dEye ? 'ROTOM? · BZZZT!' : 'ROTOM · BZZZT!'));
        el.innerHTML =
            '<div class="rotom-speech-avatar" aria-hidden="true">' +
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M13.5 2L5 13.5H11.5L9.5 22L19 10.5H12.5L13.5 2Z" fill="#fef08a" stroke="#ffffff" stroke-width="1.2" stroke-linejoin="round"/></svg></div>' +
            '<div class="rotom-speech-body">' +
            '<div class="rotom-speech-meta"><span class="rotom-speech-tag">' + _spkTag + '</span>' +
            '<div class="rotom-voice-wave" aria-hidden="true"><span></span><span></span><span></span></div></div>' +
            '<div class="rotom-speech-text"></div></div>' +
            '<span class="rotom-speech-caret" aria-hidden="true">▼</span>';
        const textEl = el.querySelector('.rotom-speech-text');
        document.body.appendChild(el);

        let delayMs = 0;
        if (dCls === 'boot-delay') delayMs = 2920;
        else if (dCls === 'roulette-delay') delayMs = 3000;
        else if (dCls === 'modal-delay') delayMs = 1680;
        else if (dCls === 'tab-delay') delayMs = 820;
        else if (dCls === 'elec-delay') {
            const existingV = document.getElementById('rotom-js-elec-veil');
            delayMs = (existingV && existingV.dataset.fading !== '1') ? 420 : 120;
        }

        function startTyping() {
            if (!document.contains(el) || (isSleeping && !isSleepSound)) {
                if (el.parentNode) el.remove();
                setMouthTalking(false);
                return;
            }
            if (!isSleepSound) setMouthTalking(true);
            const totalLen = msg.length;
            const totalDur = isSleepSound
                ? Math.max(550, Math.min(1800, totalLen * 32))
                : Math.max(420, Math.min(1450, totalLen * 19));
            const tStart = performance.now();
            let lastIdx = 0;
            function typeStep(now) {
                if (!document.contains(el) || (isSleeping && !isSleepSound)) {
                    activeTypeRaf = 0;
                    if (el.parentNode) el.remove();
                    setMouthTalking(false);
                    return;
                }
                const progress = Math.min(1, (now - tStart) / totalDur);
                const idx = Math.ceil(progress * totalLen);
                if (idx !== lastIdx) {
                    lastIdx = idx;
                    textEl.textContent = msg.slice(0, idx);
                }
                if (progress < 1) {
                    activeTypeRaf = requestAnimationFrame(typeStep);
                } else {
                    activeTypeRaf = 0;
                    el.classList.add('typing-done');
                    if (!isSleepSound) talkStopTimer = setTimeout(() => setMouthTalking(false), 650);
                }
            }
            activeTypeRaf = requestAnimationFrame(typeStep);
        }

        if (delayMs === 0) {
            startTyping();
        } else {
            activeTypeTimer = setTimeout(startTyping, delayMs);
        }

        activeBubbleTimer = setTimeout(() => {
            if (el.parentNode) el.remove();
            setMouthTalking(false);
        }, delayMs + (isSleepSound ? 5200 : 6400));
    }

    function showQuickBubble(msg) {
        if (!window.__rotomShowNotes || !msg) return;
        showRotomBubble(msg, '');
    }
    window.__rotomShowBubble = showRotomBubble;

    function triggerInstantTabEyeBlink() {
        const now = Date.now();
        if ((now - (window.__rotomInstantBlinkTs || 0)) < 120) return;
        const eyeWrap = document.querySelector('#rotom-body-topbar-portal .rotom-eyes-switch, .rotom-chassis-top:not(.rotom-src-hidden) .rotom-eyes-switch');
        if (!eyeWrap) return;
        window.__rotomInstantBlinkTs = now;
        window.__rotomBlinkSeq = (window.__rotomBlinkSeq || 0) + 1;
        const cls = (window.__rotomBlinkSeq % 2 === 1) ? 'blink-a' : 'blink-b';
        eyeWrap.classList.remove('blink-a', 'blink-b', 'talk-a', 'talk-b', 'look-down-a', 'look-down-b');
        void eyeWrap.offsetWidth;
        eyeWrap.classList.add(cls);
    }

    // Sync a direct document.body portal copy of .rotom-chassis-top so Safari fast-scrolling
    // inside section.stMain can NEVER clip, blank, or flicker the top Rotom bar!
    function syncTopbarPortal(force) {
        if (!force && window.__rotomIsOut) return;
        const src = document.querySelector('.stMain .rotom-chassis-top, [data-testid="stAppViewContainer"] .rotom-chassis-top');
        if (!src) return;
        let portal = document.getElementById('rotom-body-topbar-portal');
        if (!portal) {
            portal = document.createElement('div');
            portal.id = 'rotom-body-topbar-portal';
            document.body.appendChild(portal);
        }
        src.classList.add('rotom-src-hidden');
        const sig = src.getAttribute('data-portal-sig') || '';
        const srcCls = src.className.replace(/\brotom-src-hidden\b/g, '').trim();
        // Fast path: skip if signature & class match (never aborts a running animation on unchanged reruns!)
        if (!force && sig && portal.dataset.portalSig === sig && portal.dataset.srcCls === srcCls) {
            return;
        }
        // During an active Studio animation, still allow updates if the signature ACTUALLY changed (e.g. user changed Type filter / tab)
        if (!force && window.__rotomAnimActive && sig && portal.dataset.portalSig === sig) {
            return;
        }
        const srcHtml = src.innerHTML;
        if (portal.dataset.srcHtml !== srcHtml || portal.dataset.srcCls !== srcCls) {
            const blinkElapsed = Date.now() - (window.__rotomInstantBlinkTs || 0);
            const srcIdleEl = src.querySelector('.rotom-eyes-idle');
            const newEyeHtml = srcIdleEl ? srcIdleEl.innerHTML : null;
            const portalIdleEl = portal.querySelector('.rotom-eyes-idle');

            if (!force && blinkElapsed >= 0 && blinkElapsed < 560 && newEyeHtml && portalIdleEl) {
                // Case A: Instant tab blink is still running — do NOT abort .rotom-eyes-switch!
                // Swap the eye SVG seamlessly at the exact closed-lid apex (28%=154ms / 76%=418ms).
                portal.dataset.portalSig = sig;
                portal.dataset.srcHtml = srcHtml;
                portal.dataset.srcCls = srcCls;
                window.__rotomPendingEyeHtml = newEyeHtml;
                window.__rotomPendingPortalCls = srcCls;
                window.__rotomPendingFullHtml = srcHtml;
                window.__rotomPendingFullSig = sig;

                const myBlinkTs = window.__rotomInstantBlinkTs;
                if (window.__rotomEyeSwapTimer) clearTimeout(window.__rotomEyeSwapTimer);
                if (window.__rotomEyeSettleTimer) clearTimeout(window.__rotomEyeSettleTimer);

                const swapDelay = blinkElapsed < 155
                    ? (155 - blinkElapsed)
                    : (blinkElapsed < 418 ? (418 - blinkElapsed) : 0);

                window.__rotomEyeSwapTimer = setTimeout(() => {
                    window.__rotomEyeSwapTimer = 0;
                    if (window.__rotomInstantBlinkTs !== myBlinkTs) return;
                    const pNow = document.getElementById('rotom-body-topbar-portal');
                    const pIdle = pNow && pNow.querySelector('.rotom-eyes-idle');
                    if (pIdle && window.__rotomPendingEyeHtml) {
                        pIdle.innerHTML = window.__rotomPendingEyeHtml;
                    }
                    syncEyeEggState(pNow || portal);
                }, swapDelay);

                const settleDelay = Math.max(0, 575 - blinkElapsed);
                window.__rotomEyeSettleTimer = setTimeout(() => {
                    window.__rotomEyeSettleTimer = 0;
                    if (window.__rotomInstantBlinkTs !== myBlinkTs) return;
                    const pNow = document.getElementById('rotom-body-topbar-portal');
                    if (!pNow || !window.__rotomPendingFullHtml) return;
                    pNow.className = window.__rotomPendingPortalCls || pNow.className;
                    pNow.innerHTML = window.__rotomPendingFullHtml;
                    const ew = pNow.querySelector('.rotom-eyes-switch');
                    if (ew) ew.classList.remove('blink-a', 'blink-b');
                    syncEyeEggState(pNow);
                }, settleDelay);
            } else if (!force && blinkElapsed >= 560 && blinkElapsed < 2400 && newEyeHtml && portalIdleEl && portalIdleEl.innerHTML !== newEyeHtml) {
                // Case B: Instant blink already finished (slower tab load) — smooth 2-stage lid morph!
                portal.dataset.portalSig = sig;
                portal.dataset.srcHtml = srcHtml;
                portal.dataset.srcCls = srcCls;
                const myBlinkTs = window.__rotomInstantBlinkTs;
                if (window.__rotomEyeSwapTimer) clearTimeout(window.__rotomEyeSwapTimer);
                if (window.__rotomEyeSettleTimer) clearTimeout(window.__rotomEyeSettleTimer);

                portalIdleEl.classList.remove('eye-morph-in');
                void portalIdleEl.offsetWidth;
                portalIdleEl.classList.add('eye-morph-out');
                window.__rotomEyeSwapTimer = setTimeout(() => {
                    window.__rotomEyeSwapTimer = 0;
                    if (window.__rotomInstantBlinkTs !== myBlinkTs) return;
                    const pNow = document.getElementById('rotom-body-topbar-portal');
                    if (!pNow) return;
                    pNow.className = srcCls;
                    pNow.innerHTML = srcHtml;
                    const ew = pNow.querySelector('.rotom-eyes-switch');
                    if (ew) ew.classList.remove('blink-a', 'blink-b');
                    const pIdle = pNow.querySelector('.rotom-eyes-idle');
                    if (pIdle) {
                        pIdle.classList.add('eye-morph-out');
                        void pIdle.offsetWidth;
                        pIdle.classList.remove('eye-morph-out');
                        pIdle.classList.add('eye-morph-in');
                        setTimeout(() => pIdle.classList.remove('eye-morph-in'), 190);
                    }
                    syncEyeEggState(pNow);
                }, 95);
            } else {
                // Case C: Normal rerun or forced sync
                if (window.__rotomEyeSwapTimer) { clearTimeout(window.__rotomEyeSwapTimer); window.__rotomEyeSwapTimer = 0; }
                if (window.__rotomEyeSettleTimer) { clearTimeout(window.__rotomEyeSettleTimer); window.__rotomEyeSettleTimer = 0; }
                portal.dataset.portalSig = sig;
                portal.dataset.srcHtml = srcHtml;
                portal.dataset.srcCls = srcCls;
                portal.className = srcCls;
                portal.innerHTML = srcHtml;
                if (!force && blinkElapsed >= 0 && blinkElapsed < 2400) {
                    const ew = portal.querySelector('.rotom-eyes-switch');
                    if (ew) ew.classList.remove('blink-a', 'blink-b');
                }
            }
        } else if (sig) {
            portal.dataset.portalSig = sig;
        }
        syncEyeEggState(portal);
    }

    function syncEyeEggState(portal) {
        if (!portal) return;
        // Keep Easter Egg flags & live speech-bubble badge strictly synced with the actually visible DOM eyes!
        const hasDittoEyes = !!portal.querySelector('.rotom-ditto-eyes');
        const hasMnoEyes = !!portal.querySelector('.rotom-missingno-eyes');
        window.__rotomLiveDitto = hasDittoEyes;
        window.__rotomLiveMno = hasMnoEyes;
        const _syncTag = document.querySelector('#rotom-js-speech-bubble .rotom-speech-tag');
        if (_syncTag && !document.querySelector('div[data-testid="stDialog"] .rotom-ditto-eyes')) {
            _syncTag.textContent = hasMnoEyes ? 'ERR0R · #0000' : (hasDittoEyes ? 'ROTOM? · BZZZT!' : 'ROTOM · BZZZT!');
        }
    }

    // Watch read-only Python speech triggers (never mutating React's DOM!)
    function scanTriggers() {
        syncTopbarPortal();
        // Auto-trigger Laser-Scanner-Sweep whenever a Pokédex Entry modal opens or switches Pokémon
        const modalTop = document.querySelector('div[data-testid="stDialog"] .rotom-modal-topbar');
        if (modalTop) {
            const titleEl = modalTop.querySelector('.rotom-title-main, .rotom-modal-title') || modalTop;
            const entrySig = (titleEl.textContent || '').trim().slice(0, 64);
            if (entrySig && entrySig !== (window.__rotomLastModalEntry || '')) {
                window.__rotomLastModalEntry = entrySig;
                setTimeout(() => {
                    if (typeof window.__rotomPlaySpecialAnim === 'function') {
                        window.__rotomPlaySpecialAnim('laser', '', false, true);
                    }
                }, 50);
            }
        } else {
            window.__rotomLastModalEntry = '';
        }

        // Promote tab-switch hardware animation onto document.body so Streamlit reruns NEVER cut it off!
        // Cache each tab's exact HTML so future clicks launch instantaneously at 0ms before Python even finishes!
        const srcCurtains = document.querySelectorAll('.stMain .rotom-tab-curtain[data-sw-seq], [data-testid="stAppViewContainer"] .rotom-tab-curtain[data-sw-seq]');
        srcCurtains.forEach((sc) => {
            const cSeq = parseInt(sc.getAttribute('data-sw-seq') || '0', 10);
            sc.style.display = 'none';
            // Remember exact curtain markup per tab class (is-dex, is-hunts, is-lexikon, is-planner, is-stats, is-studio)
            const tMatch = sc.className.match(/\bis-(dex|hunts|lexikon|planner|stats|studio)\b/);
            if (tMatch) {
                window.__rotomTabCurtainCache = window.__rotomTabCurtainCache || {};
                window.__rotomTabCurtainCache[tMatch[1]] = sc.outerHTML;
            }
            if (cSeq > (window.__rotomLastTabCurtainSeq || 0)) {
                window.__rotomLastTabCurtainSeq = cSeq;
                // If an instant 0ms JS curtain is ALREADY playing for this switch, don't restart it (avoids double-jump stutter!)
                const existing = document.getElementById('rotom-body-tab-curtain');
                if (existing && (Date.now() - (window.__rotomInstantCurtainTs || 0)) < 1600) {
                    return;
                }
                if (existing) existing.remove();
                const clone = sc.cloneNode(true);
                clone.id = 'rotom-body-tab-curtain';
                clone.style.display = '';
                clone.style.zIndex = '999984';
                document.body.appendChild(clone);
                document.body.classList.add('rotom-curtain-playing');
                setTimeout(() => {
                    const live = document.getElementById('rotom-body-tab-curtain');
                    if (live && live.getAttribute('data-sw-seq') === String(cSeq)) {
                        live.remove();
                        document.body.classList.remove('rotom-curtain-playing');
                    }
                }, 1950);
            }
        });

        const triggers = document.querySelectorAll('.rotom-speech-trigger');
        if (!triggers.length) return;
        let latest = null;
        let maxSeq = window.__rotomLastTriggerSeq || 0;
        triggers.forEach((tr) => {
            const seq = parseInt(tr.getAttribute('data-seq') || '0', 10);
            if (seq > maxSeq) {
                maxSeq = seq;
                latest = tr;
            }
        });
        if (latest) {
            window.__rotomLastTriggerSeq = maxSeq;
            const msg = latest.getAttribute('data-msg') || '';
            const delayCls = latest.getAttribute('data-delay') || '';
            if (msg) showRotomBubble(msg, delayCls);
        }

        // Auto-scroll Random Hunt Radar animation cleanly into view on fresh roll
        const recWrap = document.querySelector('.rotom-rec-wrap[data-roll-seq]');
        if (recWrap) {
            const rSeq = parseInt(recWrap.getAttribute('data-roll-seq') || '0', 10);
            if (rSeq > (window.__rotomLastRollSeq || 0)) {
                window.__rotomLastRollSeq = rSeq;
                const ensureVisible = () => {
                    const el = document.querySelector('.rotom-rec-wrap');
                    if (!el) return;
                    const rect = el.getBoundingClientRect();
                    const vh = window.innerHeight || document.documentElement.clientHeight || 800;
                    if (rect.bottom > vh - 24 || rect.top < 145) {
                        el.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' });
                    }
                };
                requestAnimationFrame(() => setTimeout(ensureVisible, 60));
                setTimeout(ensureVisible, 260);
            }
        }

        // Auto-scroll smoothly to top when opening an Ability Pokémon panel
        const topEl = document.querySelector('[data-scroll-top-seq]');
        if (topEl) {
            const tSeq = parseInt(topEl.getAttribute('data-scroll-top-seq') || '0', 10);
            if (tSeq > 0 && tSeq !== (window.__rotomLastTopSeq || 0)) {
                window.__rotomLastTopSeq = tSeq;
                const doScrollTop = () => {
                    try {
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                        document.documentElement.scrollTop = 0;
                        document.body.scrollTop = 0;
                    } catch (_) {}
                    document.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], section.main, .stMain').forEach((sc) => {
                        try {
                            sc.scrollTo({ top: 0, behavior: 'smooth' });
                        } catch (_) {
                            sc.scrollTop = 0;
                        }
                    });
                    const el = document.querySelector('[data-scroll-top-seq]');
                    if (el && typeof el.scrollIntoView === 'function') {
                        try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (_) {}
                    }
                };
                requestAnimationFrame(() => setTimeout(doScrollTop, 40));
                setTimeout(doScrollTop, 220);
            }
        }
    }
    let scanRaf = 0;
    let scanDelayTimer = 0;
    function scheduleScan() {
        if (document.body.classList.contains('rotom-curtain-playing')) {
            if (scanDelayTimer) return;
            scanDelayTimer = setTimeout(() => {
                scanDelayTimer = 0;
                scanTriggers();
            }, 110);
            return;
        }
        if (scanRaf) return;
        scanRaf = requestAnimationFrame(() => {
            scanRaf = 0;
            scanTriggers();
        });
    }
    const mo = new MutationObserver((mutations) => {
        // Ignore self-mutations inside bubble, portal, or free-flight layer so typewriter never triggers layout scans
        for (let i = 0; i < mutations.length; i++) {
            const tgt = mutations[i].target;
            if (!tgt || !tgt.closest) continue;
            if (tgt.closest('#rotom-js-speech-bubble, #rotom-body-topbar-portal, .rotom-free-layer')) {
                continue;
            }
            scheduleScan();
            return;
        }
    });
    mo.observe(document.body, {
        childList: true,
        subtree: true,
        attributes: true,
        attributeFilter: ['data-seq', 'data-msg', 'data-roll-seq', 'data-scroll-top-seq', 'data-portal-sig'],
    });
    scanTriggers();

    // Spontaneous idle personality micro-animations every 14–21s (wink, curious tilt, happy bounce)

    const ROTOM_ANIM_ASSETS = __ROTOM_RIG_ASSETS_JSON__;

    function buildHiResRotomHtml(isShiny) {
        const src = isShiny ? ROTOM_ANIM_ASSETS.shiny : ROTOM_ANIM_ASSETS.normal;
        const arcCol = isShiny ? '#fde047' : '#67e8f9';
        const arcCol2 = isShiny ? '#fb7185' : '#38bdf8';
        return (
            '<div class="rotom-hi-wrap">' +
            '<div class="rotom-hi-halo"></div>' +
            `<svg class="rotom-hi-arcs" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">` +
            `<path d="M12 42 L26 36 L19 52 L31 48" stroke="${arcCol}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>` +
            `<path d="M108 42 L94 36 L101 52 L89 48" stroke="${arcCol}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>` +
            `<path d="M24 84 L32 76 L26 92" stroke="${arcCol2}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>` +
            `<path d="M96 84 L88 76 L94 92" stroke="${arcCol2}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>` +
            '</svg>' +
            `<img class="rotom-hd-anim" src="${src}" alt="Rotom" decoding="async" />` +
            '</div>'
        );
    }

    function cleanupFreeFlight() {
        if (freeFlightRaf) { cancelAnimationFrame(freeFlightRaf); freeFlightRaf = null; }
        window.__rotomIsOut = false;
        document.querySelectorAll('.rotom-free-layer').forEach((n) => n.remove());
        document.querySelectorAll('.fx-rotom-away').forEach((b) => b.classList.remove('fx-rotom-away'));
        document.querySelectorAll('.rotom-eyes-svg.fx-departed').forEach((e) => e.classList.remove('fx-departed'));
    }

    function spawnReentryRing(layer, x, y) {
        const r = document.createElement('div');
        r.className = 'rotom-reentry-ring';
        r.style.left = x + 'px';
        r.style.top = y + 'px';
        layer.appendChild(r);
        setTimeout(() => r.remove(), 480);
    }

    function spawnTrailSpark(layer, x, y, color) {
        const sp = document.createElement('div');
        sp.className = 'rotom-trail-spark';
        sp.style.left = (x + (Math.random() - 0.5) * 16) + 'px';
        sp.style.top = (y + (Math.random() - 0.5) * 16) + 'px';
        sp.style.background = color;
        sp.style.boxShadow = '0 0 10px ' + color;
        layer.appendChild(sp);
        setTimeout(() => sp.remove(), 580);
    }

    function playOutOfChassis(kind, customMsg, forceShiny) {
        cleanupFreeFlight();
        const { bar, eyes } = getActiveRotomNodes();
        if (!bar || !eyes.length) return;

        const eRect = eyes[0].getBoundingClientRect();
        const ox = eRect.left + eRect.width / 2;
        const oy = eRect.top + eRect.height / 2;
        const vw = window.innerWidth || 1200;
        const vh = window.innerHeight || 800;

        // 1-in-20 Shiny Rotom Easter Egg (or guaranteed in Studio Shiny-Rotom preview!)
        const isShinyRotom = !!forceShiny || Math.random() < 0.05;

        // Completely clear top bar so Rotom is 100% gone with zero competing animations
        window.__rotomIsOut = true;
        const oldB = document.getElementById('rotom-js-speech-bubble');
        if (oldB) oldB.remove();
        bar.classList.add('fx-rotom-away');
        eyes.forEach((e) => e.classList.add('fx-departed'));

        const layer = document.createElement('div');
        layer.className = 'rotom-free-layer';
        document.body.appendChild(layer);
        spawnReentryRing(layer, ox, oy);

        const sprite = document.createElement('div');
        sprite.className = 'rotom-free-sprite' + (isShinyRotom ? ' is-shiny' : '');
        sprite.innerHTML = buildHiResRotomHtml(isShinyRotom);
        layer.appendChild(sprite);

        // Precompute real Pokémon card target (if on Living Dex / Hunts / Planner) + tab-aware smart comments
        let cardTx = vw * 0.5, cardTy = vh * 0.42;
        let inspectedMsg = '';
        if (kind === 'card_inspect') {
            const tabKey = window.__rotomActiveTab || 'dex';
            const pickNonRep = (arr) => {
                const last = window.__rotomLastCompMsg || '';
                const pool = arr.filter((m) => m !== last);
                const chosen = (pool.length ? pool : arr)[Math.floor(Math.random() * (pool.length ? pool.length : arr.length))];
                window.__rotomLastCompMsg = chosen;
                return chosen;
            };
            const cands = Array.from(document.querySelectorAll('.card, .hunt-card, .planner-target-card'))
                .filter((el) => {
                    const r = el.getBoundingClientRect();
                    return r.width > 60 && r.top > 135 && r.bottom < vh - 40 && r.left > 20 && r.right < vw - 20;
                });
            if (cands.length && (tabKey === 'dex' || tabKey === 'hunts' || tabKey === 'planner')) {
                const pick = cands[Math.floor(Math.random() * cands.length)];
                const cr = pick.getBoundingClientRect();
                cardTx = cr.left + cr.width / 2;
                cardTy = cr.top + cr.height / 2 - 18;
                const nmEl = pick.querySelector('.name, .hunt-name, .list-name');
                const pokeName = nmEl ? (nmEl.textContent || '').trim() : '';
                if (pokeName) {
                    if (pick.classList.contains('hunt-card') || tabKey === 'hunts') {
                        inspectedMsg = pickNonRep([
                            `Bleib bei ${pokeName} dran! Mein Shiny-Radar hat gerade ein richtig gutes Gefühl!`,
                            `Tipp für ${pokeName}: Du kannst hier einfach die Leertaste drücken, um +1 Encounter zu zählen!`,
                            `Ich feuere dich bei ${pokeName} an — der nächste Encounter könnte schon der Glitzer-Treffer sein!`,
                            `Schon ein paar Phasen für ${pokeName} gesammelt? Vergiss nicht, die Fang-Phase sauber zu loggen!`,
                        ]);
                    } else if (pick.classList.contains('caught')) {
                        inspectedMsg = pickNonRep([
                            `Dein Shiny ${pokeName} funkelt einfach überragend — absolutes Highlight im Living Dex!`,
                            `${pokeName} sieht in der Vitrine-Ansicht bestimmt richtig edel aus — probier die Ansicht oben rechts mal aus!`,
                            `Glückwunsch nochmal zu Shiny ${pokeName}! Klick drauf, um im 3D-Scan Normal & Shiny zu vergleichen!`,
                            `Bei ${pokeName} kannst du in der Boxen-Ansicht direkt prüfen, wie voll deine 30er-HOME-Box schon ist!`,
                        ]);
                    } else {
                        inspectedMsg = pickNonRep([
                            `Psst… ${pokeName} fehlt dir noch! Wäre das nicht ein starkes nächstes Shiny-Ziel?`,
                            `Klick mal auf ${pokeName} — im Fundorte-Tab zeige ich dir alle HOME-Editionen, wo du es fangen kannst!`,
                            `Tipp: Markier ${pokeName} mit ☆ Wunschliste im Eintrag, dann vergisst du es beim nächsten Hunt nicht!`,
                            `${pokeName} wartet noch auf seinen Glitzer-Moment! Im Editions-Planer kannst du es mit 1 Klick als Hunt starten!`,
                        ]);
                    }
                }
            }
            if (!inspectedMsg) {
                const tabTips = {
                    dex: [
                        'Tipp im Living Dex: Probier oben rechts mal die 30er-Boxen-Ansicht für den 1:1-Abgleich mit Pokémon HOME!',
                        'Mit der Familien-Ansicht siehst du sofort, in welcher Entwicklungsreihe noch genau ein Shiny fehlt!',
                        'Du kannst beim Typ-Filter erst 1 Typ wählen und bei Bedarf direkt darunter einen 2. Typ für Doppeltypen kombinieren!',
                        'Im Pokédex-Eintrag kannst du mit den Pfeiltasten ← und → blitzschnell durch alle Pokémon blättern!',
                        'Tipp: Schalte oben rechts auf „Normal“, wenn du die Original-3D-Modelle mit deinen Shinys vergleichen willst!',
                    ],
                    hunts: [
                        'Tipp bei Aktiven Hunts: Drück einfach die Leertaste, um Encounter blitzschnell hochzuzählen!',
                        'Kein Plan, was du als Nächstes hunten sollst? Lass unten den Zufalls-Radar ein Ziel auswürfeln!',
                        'Klick einfach oben auf eine aktive Hunt-Kachel, um direkt den 3D-Pokédex-Eintrag & Fangraten-Rechner zu öffnen!',
                        'Selbst über Odds nicht aufgeben — statistisch zählt jeder neue Encounter genauso frisch wie der erste!',
                    ],
                    locations: [
                        'Tipp im Fundort-Dex: Aktivier „Nur fehlende Shinys“, um sofort zu sehen, wo sich die nächste Jagd lohnt!',
                        'Im Suchfeld unter der Karte kannst du auch direkt nach Bedingungen wie „nachts“ oder „Regen“ filtern!',
                        'Bei Legenden: Arceus kannst du oben zwischen allen 5 Gebiets-Maps und bei Karmesin/Purpur zu beiden DLCs wechseln!',
                        'Nutze die Schnellsuche rechts neben der Karte, um in Sekunden jede einzelne Route oder Höhle anzuspringen!',
                    ],
                    moves: [
                        'Shiny-Hunter-Tipp: Trugschlag + Pilzspore (z. B. Kapilz) ist die sicherste Fang-Kombo für seltene Shinys!',
                        'Fahr einfach mit der Maus über eine Attacken-Kachel, um die komplette Effekt-Beschreibung zu lesen!',
                        'Sortier die Attacken mal nach Stärke — manche Spezial-Attacken sprengen echt jede Skala!',
                        'Übrigens: In jedem Pokédex-Eintrag findest du im Attacken-Tab das komplette Learnset pro Edition!',
                    ],
                    abilities: [
                        'Shiny-Hunter-Tipp: „Flammkörper“ oder „Magmapanzer“ halbiert die Schrittzahl beim Masuda-Züchten!',
                        '„Feuchtigkeit“ verhindert Finale & Explosion — rettet dir im Ernstfall ein seltenes Shiny!',
                        'Klick auf den Pokéball-Button rechts neben einer Fähigkeit, um alle Pokémon inkl. Versteckter Fähigkeit zu sehen!',
                        'Du kannst hier im Suchfeld auch direkt einen Pokémon-Namen eintippen, um alle seine Fähigkeiten zu finden!',
                    ],
                    items: [
                        'Pflicht-Item für jeden Hunter: Der Schillerpin aus den Basis-Items erhöht deine Shiny-Chance massiv!',
                        'Filter mal nach „Entwicklung & Steine“, um alle Evolutions-Items für fehlende Living-Dex-Entwicklungen zu sehen!',
                        'Mit Ewigstein & Fatumknoten bereitest du perfekte Zucht-Eltern für die Masuda-Methode vor!',
                        'Fahr mit der Maus über eine Item-Karte, um die volle Beschreibung und den Nutzen sofort zu sehen!',
                    ],
                    planner: [
                        'Tipp im Editions-Planer: Wähl einfach die Edition, die gerade in deiner Switch steckt, und filtere auf Wunschliste!',
                        'Schau vor langen Legendär-Resets unbedingt kurz in den Shiny-Lock-Scanner — spart dir Stunden!',
                        'Mit einem Klick auf „+“ startest du ein offenes Editions-Ziel direkt als aktiven Hunt!',
                        'Kombinier den Planer mit dem Fundort-Dex, um die beste Route & Fang-Bedingung direkt nachzuschauen!',
                    ],
                    stats: [
                        'Tipp bei Auswertungen: Schau dir die Methoden-Heatmap an — spannend, welche Methode bei dir am meisten Shinys bringt!',
                        'In der Chronik & Meilensteine-Ansicht findest du deine freigeschalteten Live-Trophäen und Rekorde!',
                        'Prüfe im Regionen-Chart, welche Generation als Nächstes am dichtesten an den 100 % steht!',
                        'Ein Blick in die Typen-Verteilung zeigt dir sofort, welcher Typ in deinem Living Dex noch Nachholbedarf hat!',
                    ],
                    studio: [
                        'Tipp im Rotom-Studio: Du kannst dir deinen Lieblings-Look fest pinnen oder alle 18 Typ-Looks durchprobieren!',
                        'Probier ruhig mal die Spezial-Skins wie Obsidian Carbon, Terakristall oder Retro-GameBoy — jeder hat eigene Sprüche!',
                        'Vergiss unten im System-Bereich ab und zu kein CSV-Backup deiner Sammlung — sicher ist sicher!',
                        'Psst… wenn du mir oben 3× schnell hintereinander in die Augen piekst, passiert was Elektrisierendes!',
                    ],
                };
                inspectedMsg = pickNonRep(tabTips[tabKey] || tabTips.dex);
            }
        }

        // Floating speech bubble that tracks Rotom's live position!
        const defaultMsgs = {
            fly_loop: 'Juhuu!! Einmal kurz die Schaltkreise durchlüften — bereit für das nächste Shiny!',
            edge_peek: 'Buh!! Hab nur kurz vom Rand aus geschaut, welches Pokémon du als Nächstes anpeilst!',
            cursor_chase: 'Hab deinen Mauszeiger eingeholt! Wohin steuern wir heute im Rotom Dex?',
            card_inspect: inspectedMsg,
            edge_race: 'VOLLGAS!! Einmal in Rekordzeit ums Display — meine Schaltkreise laufen auf 100 %!',
            spiral_dive: 'Huiii!! Perfekter Spiral-Sturzflug direkt in die Mitte — 10 von 10 Punkten!',
            bounce_dvd: 'Boing! Boing! Boing! Fast hätte ich exakt die Ecke getroffen — nächstes Mal klappt es!',
            peek_bottom: 'Überraschung von unten!! Ich kontrolliere nur kurz, ob hier unten noch ein Shiny steckt!',
        };
        const shinyRotomMsgs = [
            'Whoa!! Schau mal — ich glitzere heute als echtes Shiny-Rotom! Ganz schön selten, oder? Bzzzt!',
            'Überraschung!! Heute im seltenen Shiny-Rotom-Look unterwegs — schnell bewundern!',
            'Bzzzt!! Sogar dein Pokédex kann schillern — Shiny-Rotom im Anflug!',
        ];
        const bubbleText = isShinyRotom
            ? shinyRotomMsgs[Math.floor(Math.random() * shinyRotomMsgs.length)]
            : (kind === 'card_inspect' ? inspectedMsg : (customMsg || defaultMsgs[kind] || ''));

        let floatBubble = null;
        if (bubbleText && window.__rotomShowNotes) {
            floatBubble = document.createElement('div');
            floatBubble.className = 'rotom-floating-bubble' + (isShinyRotom ? ' is-shiny' : '');
            const tagLbl = isShinyRotom ? 'SHINY ROTOM · BZZZT!' : 'ROTOM · BZZZT!';
            floatBubble.innerHTML = `<div class="rotom-floating-bubble-tag">${tagLbl}</div><div>${bubbleText}</div>`;
            layer.appendChild(floatBubble);
        }

        const positionFloatingBubble = (rx, ry, show) => {
            if (!floatBubble) return;
            floatBubble.classList.toggle('is-visible', !!show);
            if (!show) return;
            const bw = floatBubble.offsetWidth || 260;
            const bh = floatBubble.offsetHeight || 68;
            let bx = (rx > vw * 0.54) ? (rx - bw - 104) : (rx + 104);
            let by = ry - bh * 0.5;
            bx = Math.max(16, Math.min(vw - bw - 16, bx));
            by = Math.max(100, Math.min(vh - bh - 16, by));
            floatBubble.style.transform = `translate3d(${bx.toFixed(1)}px, ${by.toFixed(1)}px, 0)`;
        };

        const finishFlight = () => {
            spawnReentryRing(layer, ox, oy);
            sprite.remove();
            if (floatBubble) floatBubble.remove();
            window.__rotomIsOut = false;
            bar.classList.remove('fx-rotom-away');
            eyes.forEach((e) => {
                e.classList.remove('fx-departed');
                e.classList.add('fx-wakeup');
                setTimeout(() => e.classList.remove('fx-wakeup'), 700);
            });
            setTimeout(() => { layer.remove(); syncTopbarPortal(); }, 520);
            // Automatically trigger dizzy eyes right after spiral dive or DVD bounce!
            if (kind === 'spiral_dive' || kind === 'bounce_dvd') {
                setTimeout(() => {
                    if (!window.__rotomIsOut && typeof window.__rotomPlaySpecialAnim === 'function') {
                        window.__rotomPlaySpecialAnim('dizzy_spin', '', false);
                    }
                }, 620);
            }
        };

        const t0 = performance.now();
        let lastSpark = 0;

        const peekRight = Math.random() < 0.5;
        const peekY = Math.max(190, Math.min(vh - 170, vh * (0.36 + Math.random() * 0.25)));
        let cx = ox, cy = oy;
        let pauseX = ox, pauseY = oy;
        let prevX = ox;
        let facing = 1;

        const durMap = {
            fly_loop: 7600,
            edge_peek: 6800,
            cursor_chase: 7800,
            card_inspect: 7000,
            edge_race: 4800,
            spiral_dive: 7600,
            bounce_dvd: 8200,
            peek_bottom: 6600,
        };
        const dur = durMap[kind] || 7200;

        function step(now) {
            const elapsed = now - t0;
            const u = Math.min(1, elapsed / dur);
            let x = ox, y = oy, rot = 0, sc = 1, op = 1;
            let showBubble = false;

            if (kind === 'fly_loop') {
                // Fly out (0..0.34) -> calm hover pause in center-view to read bubble (0.34..0.72, ~2.0s) -> swoop home (0.72..1.0)
                if (u < 0.34) {
                    const k = u / 0.34;
                    const ang = k * Math.PI;
                    x = ox + Math.sin(ang) * (vw * 0.30);
                    y = oy + (1 - Math.cos(ang)) * (vh * 0.16);
                    sc = 0.6 + 0.42 * Math.min(1, k * 1.8);
                } else if (u < 0.72) {
                    x = ox;
                    y = oy + vh * 0.32;
                    showBubble = true;
                } else {
                    const k = (u - 0.72) / 0.28;
                    const ang = Math.PI + k * Math.PI;
                    x = ox + Math.sin(ang) * (vw * 0.28);
                    y = oy + (1 - Math.cos(ang)) * (vh * 0.16);
                    sc = 1.0 - 0.42 * Math.max(0, (k - 0.5) * 2);
                }
            } else if (kind === 'edge_peek') {
                const edgeX = peekRight ? (vw - 58) : 58;
                const hideX = peekRight ? (vw + 100) : -100;
                if (u < 0.12) {
                    const k = u / 0.12;
                    x = ox + (hideX - ox) * k;
                    y = oy + (peekY - oy) * k;
                    sc = 1 - 0.3 * k;
                    op = 1 - k;
                } else if (u < 0.22) {
                    const k = (u - 0.12) / 0.10;
                    x = hideX + (edgeX - hideX) * k;
                    y = peekY;
                    facing = peekRight ? 1 : -1;
                    rot = peekRight ? -14 : 14;
                    op = 1;
                } else if (u < 0.80) {
                    // ~2.5s calm peek & read
                    x = edgeX;
                    y = peekY + Math.sin((u - 0.22) * Math.PI * 4) * 5;
                    facing = peekRight ? 1 : -1;
                    rot = peekRight ? -14 : 14;
                    showBubble = u > 0.25;
                } else {
                    const k = (u - 0.80) / 0.20;
                    const e = k * k * (3 - 2 * k);
                    x = edgeX + (ox - edgeX) * e;
                    y = peekY + (oy - peekY) * e;
                    sc = 1 - 0.38 * e;
                }
            } else if (kind === 'cursor_chase') {
                // Orbit cursor (0..0.46) -> stop & hover calmly beside cursor (0.46..0.82, ~1.9s) -> return (0.82..1.0)
                if (u < 0.46) {
                    const orbitAng = elapsed * 0.0072;
                    const tx = Math.max(80, Math.min(vw - 80, mouseX)) + Math.cos(orbitAng) * 64;
                    const ty = Math.max(140, Math.min(vh - 80, mouseY)) + Math.sin(orbitAng) * 48;
                    cx += (tx - cx) * 0.13;
                    cy += (ty - cy) * 0.13;
                    x = cx; y = cy;
                    pauseX = x; pauseY = y;
                } else if (u < 0.82) {
                    x = pauseX;
                    y = pauseY;
                    showBubble = true;
                } else {
                    const k = (u - 0.82) / 0.18;
                    const e = k * k * (3 - 2 * k);
                    x = pauseX + (ox - pauseX) * e;
                    y = pauseY + (oy - pauseY) * e;
                    sc = 1 - 0.42 * e;
                }
            } else if (kind === 'card_inspect') {
                // Fly to Pokémon (0..0.20) -> calm 2.5s hover & meaningful comment (0.20..0.78) -> return (0.78..1.0)
                if (u < 0.20) {
                    const k = u / 0.20;
                    const e = k * k * (3 - 2 * k);
                    x = ox + (cardTx - ox) * e;
                    y = oy + (cardTy - oy) * e;
                } else if (u < 0.78) {
                    x = cardTx;
                    y = cardTy;
                    showBubble = true;
                    if (now - lastSpark > 120) {
                        spawnTrailSpark(layer, x, y + 32, '#fde047');
                    }
                } else {
                    const k = (u - 0.78) / 0.22;
                    const e = k * k * (3 - 2 * k);
                    x = cardTx + (ox - cardTx) * e;
                    y = cardTy + (oy - cardTy) * e;
                    sc = 1 - 0.42 * e;
                }
            } else if (kind === 'edge_race') {
                // Fast full-Rotom perimeter lap (0..0.44, ~2.1s) -> calm hover pause (0.44..0.88) -> snap home (0.88..1.0)
                if (u < 0.44) {
                    const ru = u / 0.44;
                    const pad = 42;
                    const segs = [
                        [ox, oy, vw - pad, oy],
                        [vw - pad, oy, vw - pad, vh - pad],
                        [vw - pad, vh - pad, pad, vh - pad],
                        [pad, vh - pad, pad, oy],
                        [pad, oy, ox, oy + vh * 0.22],
                    ];
                    const lens = segs.map((s) => Math.hypot(s[2] - s[0], s[3] - s[1]));
                    const totalL = lens.reduce((a, b) => a + b, 0);
                    let dist = ru * totalL;
                    for (let i = 0; i < segs.length; i++) {
                        if (dist <= lens[i] || i === segs.length - 1) {
                            const k = lens[i] ? Math.min(1, dist / lens[i]) : 1;
                            x = segs[i][0] + (segs[i][2] - segs[i][0]) * k;
                            y = segs[i][1] + (segs[i][3] - segs[i][1]) * k;
                            break;
                        }
                        dist -= lens[i];
                    }
                    sc = 0.88;
                } else if (u < 0.88) {
                    x = ox;
                    y = oy + vh * 0.22;
                    sc = 1.0;
                    showBubble = true;
                } else {
                    const k = (u - 0.88) / 0.12;
                    const e = k * k * (3 - 2 * k);
                    x = ox;
                    y = (oy + vh * 0.22) + (oy - (oy + vh * 0.22)) * e;
                    sc = 1 - 0.42 * e;
                }
            } else if (kind === 'spiral_dive') {
                // Wide shrinking spiral down to center (0..0.42) -> hover pause (0.42..0.78) -> zoom back home (0.78..1.0)
                const cxT = vw * 0.5;
                const cyT = vh * 0.52;
                if (u < 0.42) {
                    const k = u / 0.42;
                    const ang = k * Math.PI * 4.5;
                    const rad = (1 - k) * Math.min(vw, vh) * 0.36;
                    x = cxT + Math.cos(ang) * rad;
                    y = cyT + Math.sin(ang) * rad * 0.72;
                    sc = 0.72 + 0.36 * k;
                } else if (u < 0.78) {
                    x = cxT;
                    y = cyT;
                    showBubble = true;
                } else {
                    const k = (u - 0.78) / 0.22;
                    const e = k * k * (3 - 2 * k);
                    x = cxT + (ox - cxT) * e;
                    y = cyT + (oy - cyT) * e;
                    sc = 1.05 - 0.45 * e;
                }
            } else if (kind === 'bounce_dvd') {
                // Playful DVD-screensaver bounce (0..0.58) -> calm stop in center (0.58..0.86) -> fly home (0.86..1.0)
                const marginX = 92;
                const marginTop = 170;
                const marginBot = 92;
                const bw = Math.max(200, vw - marginX * 2);
                const bh = Math.max(180, vh - marginTop - marginBot);
                const tri = (v) => {
                    const m = ((v % 2) + 2) % 2;
                    return m <= 1 ? m : (2 - m);
                };
                if (u < 0.58) {
                    const bu = u / 0.58;
                    x = marginX + tri(bu * 3.1) * bw;
                    y = marginTop + tri(bu * 2.3 + 0.25) * bh;
                    pauseX = x;
                    pauseY = y;
                    if (Math.abs(x - marginX) < 12 || Math.abs(x - (vw - marginX)) < 12) {
                        if (now - lastSpark > 140) spawnTrailSpark(layer, x, y, '#facc15');
                    }
                } else if (u < 0.86) {
                    x = pauseX;
                    y = pauseY;
                    showBubble = true;
                } else {
                    const k = (u - 0.86) / 0.14;
                    const e = k * k * (3 - 2 * k);
                    x = pauseX + (ox - pauseX) * e;
                    y = pauseY + (oy - pauseY) * e;
                    sc = 1 - 0.42 * e;
                }
            } else if (kind === 'peek_bottom') {
                // Drop off-screen (0..0.14) -> pop up from bottom center (0.14..0.28) -> pause & read (0.28..0.78) -> rocket home (0.78..1.0)
                const bxT = vw * 0.5;
                const hideY = vh + 115;
                const showY = vh - 86;
                if (u < 0.14) {
                    const k = u / 0.14;
                    x = ox + (bxT - ox) * k;
                    y = oy + (hideY - oy) * k;
                    op = 1 - k * 0.9;
                } else if (u < 0.28) {
                    const k = (u - 0.14) / 0.14;
                    const e = 1 - Math.pow(1 - k, 3);
                    x = bxT;
                    y = hideY + (showY - hideY) * e;
                    op = 1;
                } else if (u < 0.78) {
                    x = bxT;
                    y = showY + Math.sin((u - 0.28) * Math.PI * 3) * 6;
                    showBubble = true;
                } else {
                    const k = (u - 0.78) / 0.22;
                    const e = k * k * (3 - 2 * k);
                    x = bxT + (ox - bxT) * e;
                    y = showY + (oy - showY) * e;
                    sc = 1 - 0.42 * e;
                }
            }

            // Natural horizontal facing & aerodynamic banking from movement velocity
            const vx = x - prevX;
            prevX = x;
            if (kind !== 'edge_peek' && Math.abs(vx) > 0.65) {
                facing = vx > 0 ? -1 : 1;
            }
            if (kind !== 'edge_peek' && kind !== 'edge_race') {
                rot = Math.max(-16, Math.min(16, vx * 1.4));
            }
            // Subtle natural electric hover bob
            const hoverY = (kind !== 'edge_race') ? Math.sin(elapsed * 0.011) * 4.5 : 0;

            sprite.style.opacity = op.toFixed(2);
            sprite.style.transform = `translate3d(${x.toFixed(1)}px, ${(y + hoverY).toFixed(1)}px, 0) rotate(${rot.toFixed(1)}deg) scaleX(${facing}) scale(${sc.toFixed(2)})`;
            positionFloatingBubble(x, y + hoverY, showBubble);

            if (now - lastSpark > (kind === 'edge_race' ? 24 : 58) && op > 0.4) {
                lastSpark = now;
                const col = isShinyRotom
                    ? (Math.random() < 0.55 ? '#fbbf24' : '#f43f5e')
                    : (Math.random() < 0.5 ? '#38bdf8' : '#f97316');
                spawnTrailSpark(layer, x, y + hoverY, col);
            }

            if (u < 1) {
                freeFlightRaf = requestAnimationFrame(step);
            } else {
                freeFlightRaf = null;
                finishFlight();
            }
        }

        freeFlightRaf = requestAnimationFrame(step);
    }

    function getActiveRotomNodes() {
        const modalBar = document.querySelector('div[data-testid="stDialog"] .rotom-modal-topbar');
        const bar = modalBar || document.getElementById('rotom-body-topbar-portal') || document.querySelector('.rotom-chassis-top');
        const eyes = modalBar
            ? modalBar.querySelectorAll('.rotom-eyes-svg')
            : (bar ? bar.querySelectorAll('.rotom-eyes-svg') : document.querySelectorAll('.rotom-chassis-top .rotom-eyes-svg'));
        return { bar, eyes };
    }

    function clearSpecialFx() {
        if (fxCleanupTimer) { clearTimeout(fxCleanupTimer); fxCleanupTimer = null; }
        if (sleepDemoTimer) { clearTimeout(sleepDemoTimer); sleepDemoTimer = null; }
        if (sleepMurmurTimer) { clearTimeout(sleepMurmurTimer); sleepMurmurTimer = null; }
        window.__rotomAnimActive = false;
        document.querySelectorAll('.rotom-chassis-top, .rotom-modal-topbar').forEach((b) => {
            b.classList.remove('fx-overload', 'fx-ghost', 'fx-sleep', 'fx-comet', 'fx-laser');
            const lyr = b.querySelector('.rotom-fx-layer');
            if (lyr) lyr.remove();
        });
        document.querySelectorAll('.rotom-eyes-svg').forEach((e) => {
            e.classList.remove('fx-overload', 'fx-ghost', 'fx-sleep', 'fx-wakeup', 'fx-comet', 'fx-laser');
            e.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
        });
        requestAnimationFrame(() => syncTopbarPortal(false));
    }

    function applyClosedSleepEyes(eyes) {
        const NS = 'http://www.w3.org/2000/svg';
        eyes.forEach((svg) => {
            svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
            const g = document.createElementNS(NS, 'g');
            g.setAttribute('class', 'rotom-sleep-closed');
            g.setAttribute('pointer-events', 'none');
            g.innerHTML =
                '<g transform="rotate(-14 34 25)">' +
                '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                '<path d="M23 26 Q34 34 45 26" fill="none" stroke="#181213" stroke-width="3.2" stroke-linecap="round"/>' +
                '</g>' +
                '<g transform="rotate(14 84 25)">' +
                '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                '<path d="M73 26 Q84 34 95 26" fill="none" stroke="#181213" stroke-width="3.2" stroke-linecap="round"/>' +
                '</g>';
            svg.appendChild(g);
        });
    }

    const SLEEP_SOUND_POOL = [
        'Zzz… bzz… zzz…',
        '*schnarch* … bzzzt… zzz…',
        '*leises elektrisches Schnurren* … Zzz…',
        'Zzz… *murmel* … noch ein Shiny… bzz…',
        '*summt leise im Stand-by* … zzz…',
        'Pii-bzz… *schnarch* … zzz…',
        'Zzz… Akku lädt… *knister* … zzz…',
        '*gähn* … 1 zu 4096… zzz…',
        'Bzz… *schläft tief und fest* … Zzz…',
        'Zzz… *träumt von goldfunkelnden Sternen* … bzz…',
    ];

    function scheduleSleepMurmur(isFirst) {
        if (sleepMurmurTimer) { clearTimeout(sleepMurmurTimer); sleepMurmurTimer = null; }
        if (!isSleeping || sleepDemoTimer) return;
        const waitMs = isFirst
            ? (24000 + Math.floor(Math.random() * 14000))
            : (42000 + Math.floor(Math.random() * 28000));
        sleepMurmurTimer = setTimeout(() => {
            sleepMurmurTimer = null;
            if (!isSleeping || sleepDemoTimer) return;
            if (
                window.__rotomShowNotes
                && document.visibilityState === 'visible'
                && !document.querySelector('div[data-testid="stDialog"]')
                && !document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes, div[data-testid="stDialog"] .rotom-ditto-eyes')
            ) {
                const lastSleep = window.__rotomLastSleepSound || '';
                const pool = SLEEP_SOUND_POOL.filter((m) => m !== lastSleep);
                const pick = (pool.length ? pool : SLEEP_SOUND_POOL)[Math.floor(Math.random() * (pool.length ? pool.length : SLEEP_SOUND_POOL.length))];
                window.__rotomLastSleepSound = pick;
                showRotomBubble(pick, 'sleep-murmur');
            }
            scheduleSleepMurmur(false);
        }, waitMs);
    }

    function wakeUpRotom(customMsg) {
        if (!isSleeping) return;
        cancelActiveSpeechBubble();
        isSleeping = false;
        clearSpecialFx();
        const { bar, eyes } = getActiveRotomNodes();
        if (!bar) return;
        const lyr = document.createElement('div');
        lyr.className = 'rotom-fx-layer';
        const al = document.createElement('div');
        al.className = 'rotom-fx-alert';
        al.textContent = '!';
        lyr.appendChild(al);
        bar.appendChild(lyr);
        eyes.forEach((e) => {
            void e.offsetWidth;
            e.classList.add('fx-wakeup');
        });
        const wakeOpts = [
            'HUCH!! Ich war wach! Bzzzt! Hab nur kurz den Energiesparmodus getestet!',
            'Bzzzt—?! Ich hab nicht geschlafen, ich habe… meine Schaltkreise defragmentiert!',
            'Achtung, wieder voll aufgeladen! Wo waren wir stehengeblieben?!',
            'W-W-WAS?! Du bist schon zurück?! Ich hab nur mit geschlossenen Augen nach Shinys gescannt!',
            'BZZZT! System-Neustart abgeschlossen! Hab ich etwa gerade ein Shiny verpasst?!',
            'Huch! Da bist du ja wieder! Ich hab gerade von einer vollen Box voller schillernder Rayquaza geträumt!',
            'Piep! Display wieder hell — ich war die ganze Zeit auf Standby, ehrlich! Keine Sekunde geschlafen!',
            'WHOA! Mein Akku hat sich beim Nickerchen auf 102 % aufgeladen! Weiter geht die Jagd!',
            'Bzzzt… gähn… oh! Äh, ich meinte: Guten Tag, Trainer! Alle Sensoren auf 100 %!',
            'Endlich wieder Bewegung! Ich dachte schon, du hättest mich in der Alten Villa vergessen!',
            'Ups! Kurz eingedöst… zum Glück hab ich im Schlaf keine Daten gelöscht! Bzzzt!',
            'Bzzzt! Oh, hallo! Ich hab gerade geträumt, ich wär wieder in der Waschmaschine… gruselig!',
            'WACH! Voll da! Sofort einsatzbereit! Welches Shiny holen wir uns jetzt?!',
            'Huch, Maus erkannt! Ich hab nur… äh… meine Bildpunkte von innen gezählt!',
            'Krzzzt! Schöne Pause gehabt? Mein Shiny-Radar kribbelt jedenfalls wieder!',
            'ALARM!! …Ach, du bist es nur! Dachte schon, mein Display schaltet auf Nachtschicht!',
            'Bzzzt-hui! Gerade noch rechtzeitig geweckt — im Traum waren meine Begegnungen schon bei 9.999!',
            'Oh, zurück aus dem AFK-Modus! Ich hab dir schon mal virtuell die Daumen gedrückt! Bzzzt!',
        ];
        const lastWake = window.__rotomLastWakeMsg || '';
        const wakePool = wakeOpts.filter((m) => m !== lastWake);
        const pickedWake = (wakePool.length ? wakePool : wakeOpts)[Math.floor(Math.random() * (wakePool.length ? wakePool.length : wakeOpts.length))];
        const msg = customMsg || pickedWake;
        if (!customMsg) window.__rotomLastWakeMsg = pickedWake;
        if (window.__rotomShowNotes) {
            setTimeout(() => showQuickBubble(msg), 120);
        }
        fxCleanupTimer = setTimeout(clearSpecialFx, 1250);
    }

    const ANIM_QUIP_POOLS = {
        overload: [
            'BZZZ-Z-Z— ÜBERLADUNG!! Kurzschluss-Test erfolgreich!',
            'KURZSCHLUSS!! 999.999 VOLT — meine Schaltkreise funkeln!',
            'ALARMSTUFE ROTOM!! Maximale Spannung auf dem Display!',
            'KRZZZT!! Keine Sorge, dein Living Dex ist blitzsicher!',
        ],
        ghost: [
            'Huiii… mein Geist-Typ übernimmt kurz das Gehäuse!',
            'Spuk-Modus aktiv! Ein Gruß aus der Alten Villa!',
            'Buh!! Kurz durch die Display-Scheibe geschwebt!',
            'Spektrale Energie auf 100 % — gruselig cool, oder?',
        ],
        sleep: [
            'HUCH!! Ich war wach! Hab nur kurz den Energiesparmodus getestet!',
            'Bzzzt—?! Ich hab nicht geschlafen, ich habe… nachgedacht!',
            'Zzz… Oh! Volle Ladung wieder da! Weiter geht’s!',
            'Nur ein kurzes Sekundenschläfchen für den Akku!',
        ],
        comet: [
            'Bzzzt!! Goldener Kometen-Schauer — genau so feiern wir jedes Shiny!',
            'Sternschnuppen-Modus! Wünsch dir schnell ein Shiny!',
            'Funkel-Regen über dem Display — reine Sieger-Stimmung!',
            'Woohoo! Goldene Funken überall — Zeit für einen Volltreffer!',
        ],
        laser: [
            'Laser-Scanner kalibriert — 100 % Zielerfassung aktiv!',
            'Bzzzt! Hologramm-Sweep läuft — alle Daten glasklar!',
            'Präzisions-Scan abgeschlossen — kein Shiny entgeht mir!',
            'Taktischer Scanner bereit! Optik auf Maximum!',
        ],
        fly_loop: [
            'Juhuu!! Einmal kurz die Schaltkreise durchlüften! Bzzzt!',
            'Eine elegante Acht über das Display — Flugshow läuft!',
            'Wusstest du, dass ich eine perfekte Looping-Kurve draufhab?',
            'Kurz abheben und die Aussicht genießen! Bzzzt!',
        ],
        edge_peek: [
            'Buh!! Hab nur kurz vom Rand aus zugeschaut! Bzzzt!',
            'Psst… alles okay hier drüben? Ich spick mal kurz rein!',
            'Überraschung von der Seite! Hab dich genau im Blick!',
            'Aus sicherer Deckung grüßt dein Lieblings-Pokédex!',
        ],
        cursor_chase: [
            'Hab deinen Mauszeiger gefangen! Ganz schön flink, oder? Bzzzt!',
            'Fang mich doch! Dein Cursor ist mein neues Lieblingsspielzeug!',
            'Bzzzt! Verfolgungsjagd eröffnet — zeig mir, wie schnell du bist!',
            'Hui! Immer schön hinter dem Zeiger her!',
        ],
        edge_race: [
            'VOLLGAS!! Einmal in Rekordzeit um das gesamte Display!',
            'Turbo-Rahmen aktiviert — ich bin schneller als der Blitz!',
            'Formel-Rotom im Anflug! Alle vier Kanten in Bestzeit!',
            'Bzzzt-ZOOOM! Nächste Runde gefällig?',
        ],
        spiral_dive: [
            'Huiii!! Perfekter Spiral-Sturzflug direkt in die Mitte!',
            'Achtung, Landung! Schraube sauber gedreht!',
            'Schwindelfrei? Ich zeig dir meinen besten Wirbel-Flug!',
            'Zack — Spiral-Anflug mit 10/10 Stilpunkten!',
        ],
        bounce_dvd: [
            'Boing! Boing! Fast hätte ich exakt die Ecke getroffen!',
            'Ping! Pong! Ich könnte den ganzen Tag abprallen!',
            'Wetten, beim nächsten Stoß treffe ich genau die Ecke?',
            'Display-Flipper aktiv! Bzzzt!',
        ],
        peek_bottom: [
            'Überraschung von unten!! Ich schau nur kurz nach dem Rechten!',
            'Hallo aus dem Untergeschoss des Displays! Bzzzt!',
            'Hier unten ist alles blitzsauber — ich tauch wieder ab!',
            'Kuckuck von unten! Hast du mich kommen sehen?',
        ],
        poke_squint: [
            'Heey!! Nicht in die Augen pieksen! Bzzzt!',
            'Huch!! Reflex-Test bestanden — alles auf 100 %!',
            'Aua! Meine Optik ist kein Touch-Button! Bzzzt!',
            'Piek mich ruhig weiter — meine Augen kneifen schon Reflex-mäßig!',
        ],
        happy_flash: [
            'Bzzzt! Das sieht richtig stark aus!',
            'Juhu! So ein guter Tag für ein Shiny!',
            'Volle Punktzahl — meine Laune funkelt!',
            'Einfach perfekt! Weiter so!',
        ],
        night_wake_demo: [
            'Gähn… guten Abend! Bin jetzt hellwach!',
            'Späte Stunde, aber für deinen Dex wache ich sofort auf!',
            'Bzzzt… Augen auf! Bereit für die Nachtschicht!',
            'Müde? Ein Shiny macht uns beide sofort munter!',
        ],
        shiny_fly: [
            'Bzzzt… schau mal, wie ich heute funkel!',
            'Überraschung! Heute fliege ich in meinem seltenen Pink-Look!',
            'Na, gefällt dir mein besonderer Anstrich? Bzzzt!',
            'Ein ganz seltener Besuch über deinem Display!',
        ],
    };

    function pickAnimQuip(kind, customMsg) {
        if (customMsg) return customMsg;
        const pool = ANIM_QUIP_POOLS[kind];
        if (!pool || !pool.length) return '';
        window.__rotomLastAnimQuip = window.__rotomLastAnimQuip || {};
        const last = window.__rotomLastAnimQuip[kind] || '';
        const filtered = pool.filter((m) => m !== last);
        const pick = (filtered.length ? filtered : pool)[Math.floor(Math.random() * (filtered.length ? filtered.length : pool.length))];
        window.__rotomLastAnimQuip[kind] = pick;
        return pick;
    }

    window.__rotomPlaySpecialAnim = function(kind, customMsg, demoWake, silent) {
        if (document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes, div[data-testid="stDialog"] .rotom-ditto-eyes')) return;
        const modalOpen = !!document.querySelector('div[data-testid="stDialog"]');
        const suppressBubble = Boolean(silent) || (!customMsg && modalOpen);
        const resolvedMsg = suppressBubble ? '' : pickAnimQuip(kind, customMsg);
        if (kind === 'shiny_fly') {
            isSleeping = false;
            clearSpecialFx();
            syncTopbarPortal(true);
            playOutOfChassis('fly_loop', resolvedMsg, true);
            return;
        }
        if (['fly_loop', 'edge_peek', 'cursor_chase', 'card_inspect', 'edge_race', 'spiral_dive', 'bounce_dvd', 'peek_bottom'].includes(kind)) {
            isSleeping = false;
            clearSpecialFx();
            syncTopbarPortal(true);
            playOutOfChassis(kind, resolvedMsg, false);
            return;
        }
        customMsg = resolvedMsg;
        isSleeping = false;
        clearSpecialFx();
        syncTopbarPortal(true);
        window.__rotomAnimActive = true;
        if (kind === 'dizzy_spin') {
            const { eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M34 25 m-2 0 a2 2 0 1 0 4 0 a4.5 4.5 0 1 0 -9 0 a7.5 7.5 0 1 0 15 0" fill="none" stroke="#0284c7" stroke-width="2.4" stroke-linecap="round"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M84 25 m2 0 a2 2 0 1 1 -4 0 a4.5 4.5 0 1 1 9 0 a7.5 7.5 0 1 1 -15 0" fill="none" stroke="#0284c7" stroke-width="2.4" stroke-linecap="round"/>' +
                    '</g>';
                svg.appendChild(g);
                svg.classList.add('fx-overload');
            });
            const dMsgs = [
                'Ugh… mir ist ganz schwindelig! Die ganzen 1.025 Pokémon drehen sich im Kreis!',
                'Bzzzt… kurz den Kreisel-Kompass neu kalibrieren — alles wackelt!',
                'Hilfe, mein Display dreht sich! Zu viele Spiral-Flüge auf einmal!',
            ];
            const msg = customMsg || dMsgs[Math.floor(Math.random() * dMsgs.length)];
            if (!suppressBubble && window.__rotomShowNotes) setTimeout(() => showQuickBubble(msg), 80);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2600);
            return;
        }
        if (kind === 'curious_tilt') {
            const { bar, eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<ellipse cx="37" cy="22" rx="7.2" ry="10.2" fill="#0ea5e9"/>' +
                    '<circle cx="35" cy="18" r="2.2" fill="#e0f2fe"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<ellipse cx="87" cy="27" rx="5.2" ry="7.4" fill="#0ea5e9"/>' +
                    '<path d="M74 12 L94 16" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>' +
                    '</g>';
                svg.appendChild(g);
            });
            if (bar) {
                const lyr = document.createElement('div');
                lyr.className = 'rotom-fx-layer';
                const q = document.createElement('div');
                q.className = 'rotom-fx-alert';
                q.textContent = '?';
                q.style.borderColor = '#38bdf8';
                q.style.color = '#7dd3fc';
                lyr.appendChild(q);
                bar.appendChild(lyr);
            }
            const cMsgs = [
                'Hmm? Was hast du da gerade vor? Mein Neugier-Sensor schlägt voll aus!',
                'Interessant… ich schau mal ganz genau hin, welches Shiny als Nächstes dran ist!',
                'Wait — war da gerade ein Glitzern im hohen Gras? Ich prüf das mal!',
            ];
            const msg = customMsg || cMsgs[Math.floor(Math.random() * cMsgs.length)];
            if (!suppressBubble && window.__rotomShowNotes) setTimeout(() => showQuickBubble(msg), 80);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2500);
            return;
        }
        if (kind === 'shy_blush') {
            const { eyes } = getActiveRotomNodes();
            const blushGroups = [];
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.style.opacity = '0';
                g.style.transition = 'opacity 0.28s ease';
                g.innerHTML =
                    '<ellipse cx="17" cy="36" rx="7" ry="4" fill="#fb7185" fill-opacity="0.45">' +
                    '<animate attributeName="fill-opacity" values="0.45;0.82;0.58;0.80" dur="1.4s" repeatCount="indefinite"/>' +
                    '</ellipse>' +
                    '<ellipse cx="101" cy="36" rx="7" ry="4" fill="#fb7185" fill-opacity="0.45">' +
                    '<animate attributeName="fill-opacity" values="0.45;0.82;0.58;0.80" dur="1.4s" repeatCount="indefinite"/>' +
                    '</ellipse>' +
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<g><animateTransform attributeName="transform" type="translate" values="-3 0; 3 1.5; 3 1.5" keyTimes="0;0.22;1" dur="2.3s" fill="freeze"/>' +
                    '<ellipse cx="36" cy="25.5" rx="7" ry="10.2" fill="#0ea5e9"/>' +
                    '<circle cx="34" cy="20.5" r="2.2" fill="#e0f2fe"/>' +
                    '</g></g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<g><animateTransform attributeName="transform" type="translate" values="-3 0; 3 1.5; 3 1.5" keyTimes="0;0.22;1" dur="2.3s" fill="freeze"/>' +
                    '<ellipse cx="86" cy="25.5" rx="7" ry="10.2" fill="#0ea5e9"/>' +
                    '<circle cx="84" cy="20.5" r="2.2" fill="#e0f2fe"/>' +
                    '</g></g>';
                svg.appendChild(g);
                blushGroups.push(g);
            });
            requestAnimationFrame(() => {
                blushGroups.forEach((g) => {
                    if (g.isConnected) g.style.opacity = '1';
                });
            });
            const sMsgs = [
                'Öhm… hör auf mich so anzustarren, meine Kühlung läuft gleich rot an! Bzzzt!',
                'Ach, ich bin doch nur ein ganz normaler Rotom Dex… danke trotzdem!',
                'H-hey, mach mich nicht verlegen — sonst vergesse ich noch, wo dein Schillerpin liegt!',
            ];
            const msg = customMsg || sMsgs[Math.floor(Math.random() * sMsgs.length)];
            if (!suppressBubble && window.__rotomShowNotes) setTimeout(() => showQuickBubble(msg), 80);
            setTimeout(() => {
                blushGroups.forEach((g) => {
                    if (g.isConnected) g.style.opacity = '0';
                });
            }, 2340);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2650);
            return;
        }
        if (kind === 'hype_stars') {
            const { bar, eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M34 11 L37.2 21 L46 25 L37.2 29 L34 39 L30.8 29 L22 25 L30.8 21 Z" fill="#f59e0b" stroke="#fde047" stroke-width="1.2"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M84 11 L87.2 21 L96 25 L87.2 29 L84 39 L80.8 29 L72 25 L80.8 21 Z" fill="#f59e0b" stroke="#fde047" stroke-width="1.2"/>' +
                    '</g>';
                svg.appendChild(g);
                svg.classList.add('fx-comet');
            });
            if (bar) {
                const lyr = document.createElement('div');
                lyr.className = 'rotom-fx-layer';
                for (let i = 0; i < 4; i++) {
                    const cm = document.createElement('span');
                    cm.className = 'rotom-fx-comet';
                    cm.style.top = (20 + i * 18) + '%';
                    cm.style.left = (14 + i * 12) + '%';
                    cm.style.animationDelay = (i * 0.14) + 's';
                    cm.style.setProperty('--cx0', '-80px');
                    cm.style.setProperty('--cx1', '420px');
                    lyr.appendChild(cm);
                }
                bar.appendChild(lyr);
            }
            const hMsgs = [
                'BOAH!! Mein Shiny-Hype-Level ist gerade bei über 9.000!! Holen wir uns noch eins!',
                'Heute ist DER Tag — ich spüre es bis in die letzte Leiterbahn! Los geht’s!',
                'Sternen-Augen aktiviert! Deine Sammlung sieht einfach unfassbar stark aus!',
            ];
            const msg = customMsg || hMsgs[Math.floor(Math.random() * hMsgs.length)];
            if (!suppressBubble && window.__rotomShowNotes) setTimeout(() => showQuickBubble(msg), 80);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2600);
            return;
        }
        if (kind === 'poke_squint') {
            const { eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M25 18 L41 25 L25 32" fill="none" stroke="#181213" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M93 18 L77 25 L93 32" fill="none" stroke="#181213" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>' +
                    '</g>';
                svg.appendChild(g);
            });
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 80);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2200);
            return;
        }
        if (kind === 'happy_flash') {
            const { eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M23 28 Q34 15 45 28" fill="none" stroke="#0284c7" stroke-width="3.6" stroke-linecap="round"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff"/>' +
                    '<path d="M73 28 Q84 15 95 28" fill="none" stroke="#0284c7" stroke-width="3.6" stroke-linecap="round"/>' +
                    '</g>';
                svg.appendChild(g);
                svg.classList.add('fx-comet');
            });
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 80);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2200);
            return;
        }
        if (kind === 'night_wake_demo') {
            const { eyes } = getActiveRotomNodes();
            eyes.forEach((svg) => {
                const NS = 'http://www.w3.org/2000/svg';
                svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                const g = document.createElementNS(NS, 'g');
                g.setAttribute('class', 'rotom-sleep-closed');
                g.setAttribute('pointer-events', 'none');
                g.innerHTML =
                    '<g transform="rotate(-14 34 25)">' +
                    '<path d="M18 22L50 22L50 3L18 3Z" fill="#c92d23"/><line x1="20" y1="22" x2="48" y2="22" stroke="#181213" stroke-width="2"/>' +
                    '</g>' +
                    '<g transform="rotate(14 84 25)">' +
                    '<path d="M68 22L100 22L100 3L68 3Z" fill="#c92d23"/><line x1="70" y1="22" x2="98" y2="22" stroke="#181213" stroke-width="2"/>' +
                    '</g>';
                svg.appendChild(g);
            });
            fxCleanupTimer = setTimeout(() => {
                eyes.forEach((svg) => {
                    svg.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                    svg.classList.add('fx-wakeup');
                    setTimeout(() => svg.classList.remove('fx-wakeup'), 700);
                });
                if (!suppressBubble && customMsg && window.__rotomShowNotes) showQuickBubble(customMsg);
                setTimeout(() => { window.__rotomAnimActive = false; syncTopbarPortal(true); }, 750);
            }, 2000);
            return;
        }
        const { bar, eyes } = getActiveRotomNodes();
        if (!bar) return;

        const lyr = document.createElement('div');
        lyr.className = 'rotom-fx-layer';
        bar.appendChild(lyr);

        if (kind === 'overload') {
            bar.classList.add('fx-overload');
            eyes.forEach((e) => e.classList.add('fx-overload'));
            const positions = [
                { l: '41%', t: '18%', d: '0s' }, { l: '57%', t: '16%', d: '0.12s' },
                { l: '38%', t: '58%', d: '0.24s' }, { l: '60%', t: '54%', d: '0.08s' },
                { l: '45%', t: '72%', d: '0.18s' }, { l: '53%', t: '74%', d: '0.28s' },
            ];
            positions.forEach((p) => {
                const b = document.createElement('span');
                b.className = 'rotom-fx-bolt';
                b.textContent = '⚡';
                b.style.left = p.l;
                b.style.top = p.t;
                b.style.animationDelay = p.d;
                lyr.appendChild(b);
            });
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 220);
            fxCleanupTimer = setTimeout(clearSpecialFx, 1950);
        } else if (kind === 'ghost') {
            bar.classList.add('fx-ghost');
            eyes.forEach((e) => e.classList.add('fx-ghost'));
            for (let i = 0; i < 8; i++) {
                const w = document.createElement('span');
                w.className = 'rotom-fx-wisp';
                w.style.left = (40 + Math.random() * 20).toFixed(1) + '%';
                w.style.animationDelay = (i * 0.18).toFixed(2) + 's';
                w.style.setProperty('--wx', ((Math.random() - 0.5) * 34).toFixed(0) + 'px');
                lyr.appendChild(w);
            }
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 150);
            fxCleanupTimer = setTimeout(clearSpecialFx, 2800);
        } else if (kind === 'sleep') {
            cancelActiveSpeechBubble();
            isSleeping = true;
            eyes.forEach((e) => e.classList.add('fx-sleep'));
            applyClosedSleepEyes(eyes);
            [
                { txt: 'z', sz: '13px', d: '0s', l: '54%' },
                { txt: 'Z', sz: '16px', d: '0.65s', l: '55.5%' },
                { txt: 'Zzz', sz: '19px', d: '1.3s', l: '57%' },
            ].forEach((z) => {
                const el = document.createElement('span');
                el.className = 'rotom-fx-zzz';
                el.textContent = z.txt;
                el.style.fontSize = z.sz;
                el.style.left = z.l;
                el.style.animationDelay = z.d;
                lyr.appendChild(el);
            });
            if (demoWake) {
                sleepDemoTimer = setTimeout(() => wakeUpRotom(customMsg), 2200);
            } else {
                scheduleSleepMurmur(true);
            }
        } else if (kind === 'comet') {
            eyes.forEach((e) => e.classList.add('fx-comet'));
            const comets = [
                { t: '18%', cx0: '-90px', cx1: '520px', d: '0s', l: '8%' },
                { t: '66%', cx0: '-80px', cx1: '480px', d: '0.16s', l: '14%' },
                { t: '34%', cx0: '-100px', cx1: '560px', d: '0.32s', l: '26%' },
                { t: '74%', cx0: '-60px', cx1: '420px', d: '0.10s', l: '48%' },
                { t: '24%', cx0: '-70px', cx1: '460px', d: '0.26s', l: '54%' },
                { t: '52%', cx0: '-90px', cx1: '480px', d: '0.42s', l: '36%' },
            ];
            comets.forEach((c) => {
                const cm = document.createElement('span');
                cm.className = 'rotom-fx-comet';
                cm.style.top = c.t;
                cm.style.left = c.l;
                cm.style.animationDelay = c.d;
                cm.style.setProperty('--cx0', c.cx0);
                cm.style.setProperty('--cx1', c.cx1);
                lyr.appendChild(cm);
            });
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 150);
            fxCleanupTimer = setTimeout(clearSpecialFx, 1750);
        } else if (kind === 'laser') {
            eyes.forEach((e) => e.classList.add('fx-laser'));
            const beam = document.createElement('span');
            beam.className = 'rotom-fx-laser-beam';
            lyr.appendChild(beam);
            if (!suppressBubble && customMsg && window.__rotomShowNotes) setTimeout(() => showQuickBubble(customMsg), 120);
            fxCleanupTimer = setTimeout(clearSpecialFx, 1350);
        } else if (kind === 'night_boot_wake') {
            // Show sleepy night-mode eyes briefly right after boot, then smoothly wake up to normal eyes
            fxCleanupTimer = setTimeout(() => {
                const { eyes: curEyes } = getActiveRotomNodes();
                curEyes.forEach((svg) => {
                    svg.querySelectorAll('.rotom-sleepy-lid, .rotom-zzz').forEach((n) => {
                        n.style.transition = 'opacity 0.45s ease, transform 0.45s ease';
                        n.style.opacity = '0';
                        n.style.transform = 'translateY(-6px)';
                    });
                    svg.classList.add('fx-wakeup');
                    setTimeout(() => svg.classList.remove('fx-wakeup'), 750);
                });
            }, 5600);
        }
    };

    // Auto-nap after 3 minutes of zero mouse/keyboard activity (90s late at night: 23:00–05:00)
    setInterval(() => {
        if (isSleeping) return;
        const modalOpen = !!document.querySelector('div[data-testid="stDialog"]');
        const talking = !!document.querySelector('.rotom-eyes-center.is-talking');
        const hr = new Date().getHours();
        const napAfterMs = (hr >= 23 || hr < 5) ? 90000 : 180000;
        if (!modalOpen && !talking && document.visibilityState === 'visible' && (Date.now() - lastActivityTs > napAfterMs)) {
            window.__rotomPlaySpecialAnim('sleep', '', false);
        }
    }, 15000);

    function scheduleIdleQuirk() {
        const wait = 14000 + Math.floor(Math.random() * 7500);
        setTimeout(() => {
            const talking = !!document.querySelector('.rotom-eyes-center.is-talking');
            if (!talking && !isSleeping && !window.__rotomIsOut && !document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes, div[data-testid="stDialog"] .rotom-ditto-eyes')) {
                const hr = new Date().getHours();
                const isLateNight = (hr >= 23 || hr < 5);
                const roll = Math.random();
                if (isLateNight && roll < 0.22) {
                    // Brief 3.2s drowsy blink late at night, then perks right back up
                    const { bar, eyes } = getActiveRotomNodes();
                    if (bar && eyes.length) {
                        eyes.forEach((e) => e.classList.add('fx-sleep'));
                        applyClosedSleepEyes(eyes);
                        const lyr = document.createElement('div');
                        lyr.className = 'rotom-fx-layer';
                        const z = document.createElement('span');
                        z.className = 'rotom-fx-zzz';
                        z.textContent = 'z';
                        z.style.fontSize = '14px';
                        z.style.left = '54.5%';
                        lyr.appendChild(z);
                        bar.appendChild(lyr);
                        setTimeout(() => {
                            if (!isSleeping) {
                                eyes.forEach((e) => {
                                    e.classList.remove('fx-sleep');
                                    e.querySelectorAll('.rotom-sleep-closed').forEach((n) => n.remove());
                                });
                                lyr.remove();
                            }
                        }, 3200);
                    }
                } else if (roll < 0.30) {
                    window.__rotomPlaySpecialAnim('ghost', '', false);
                } else if (roll < 0.38 && !document.querySelector('div[data-testid="stDialog"]')) {
                    const wilds = ['fly_loop', 'edge_peek', 'card_inspect'];
                    const wPick = wilds[Math.floor(Math.random() * wilds.length)];
                    window.__rotomPlaySpecialAnim(wPick, '', false);
                } else {
                    const wraps = document.querySelectorAll('.rotom-eyes-switch');
                    const quirks = ['idle-wink', 'idle-curious', 'idle-bounce'];
                    const pick = quirks[Math.floor(Math.random() * quirks.length)];
                    wraps.forEach((w) => {
                        w.classList.remove('idle-wink', 'idle-curious', 'idle-bounce');
                        void w.offsetWidth;
                        w.classList.add(pick);
                        setTimeout(() => w.classList.remove(pick), 1400);
                    });
                }
            }
            scheduleIdleQuirk();
        }, wait);
    }
    scheduleIdleQuirk();

    // Periodic ambient Rotom companion chatter respecting Rotom-Studio frequency setting
    function scheduleIdleChat() {
        const minMs = typeof window.__rotomIdleMinMs === 'number' ? window.__rotomIdleMinMs : 150000;
        const maxMs = typeof window.__rotomIdleMaxMs === 'number' ? window.__rotomIdleMaxMs : 240000;
        const isOff = minMs <= 0 || maxMs <= 0;
        const waitMs = isOff ? 30000 : (minMs + Math.floor(Math.random() * Math.max(10000, maxMs - minMs)));
        setTimeout(() => {
            const curMin = typeof window.__rotomIdleMinMs === 'number' ? window.__rotomIdleMinMs : 150000;
            const modalOpen = !!document.querySelector('div[data-testid="stDialog"]');
            const alreadyTalking = !!document.querySelector('.rotom-eyes-center.is-talking') || !!document.getElementById('rotom-js-speech-bubble');
            if (curMin > 0 && window.__rotomShowNotes && !isSleeping && !document.querySelector('.rotom-eyes-svg.fx-sleep') && !modalOpen && !alreadyTalking && !document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes, div[data-testid="stDialog"] .rotom-ditto-eyes') && document.visibilityState === 'visible') {
                const tabKey = window.__rotomActiveTab || 'dex';
                const pool = (window.__rotomIdleChats || {})[tabKey] || (window.__rotomIdleChats || {}).dex || [];
                if (pool.length) {
                    const lastIdle = window.__rotomLastIdleMsg || '';
                    const filtered = pool.filter((m) => m !== lastIdle);
                    const pick = (filtered.length ? filtered : pool)[Math.floor(Math.random() * (filtered.length ? filtered.length : pool.length))];
                    window.__rotomLastIdleMsg = pick;
                    showRotomBubble(pick, '');
                }
            }
            scheduleIdleChat();
        }, waitMs);
    }
    scheduleIdleChat();

    function updateHoverPupils(ev) {
        let curious = false;
        let shiny = false;
        const path = (ev.composedPath && ev.composedPath()) || [];
        for (let i = 0; i < Math.min(path.length, 8); i++) {
            const node = path[i];
            if (!node || !node.classList) continue;
            if (node.classList.contains('card') || node.classList.contains('list-row') || node.classList.contains('hunt-card')) {
                curious = true;
                if (node.classList.contains('caught')) {
                    shiny = true;
                }
                break;
            }
        }
        document.querySelectorAll('.rotom-eyes-svg').forEach((svg) => {
            if (svg.closest('.rotom-src-hidden')) return;
            svg.classList.toggle('pupil-curious', curious && !shiny);
            svg.classList.toggle('pupil-shiny', shiny);
        });
    }

    let eyeStareTimer = 0;
    let lastEyeStareBlushTs = 0;

    function onMove(ev) {
        mouseX = ev.clientX;
        mouseY = ev.clientY;
        lastMoveTs = performance.now();
        lastActivityTs = Date.now();
        if (document.body.classList.contains('rotom-curtain-playing')) return;
        if (isSleeping && !sleepDemoTimer) {
            wakeUpRotom('');
        }
        const isCoarsePointer = !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
        const overEyes = !isCoarsePointer && !!(ev.target && ev.target.closest && ev.target.closest('#rotom-body-topbar-portal .rotom-eyes-svg'));
        if (overEyes) {
            if (
                !eyeStareTimer &&
                !isSleeping &&
                !window.__rotomAnimActive &&
                !window.__rotomIsOut &&
                !document.querySelector('div[data-testid="stDialog"]') &&
                !document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes') &&
                (Date.now() - lastEyeStareBlushTs > 25000)
            ) {
                eyeStareTimer = setTimeout(() => {
                    eyeStareTimer = 0;
                    if (
                        !isSleeping &&
                        !window.__rotomAnimActive &&
                        !window.__rotomIsOut &&
                        !document.querySelector('div[data-testid="stDialog"]') &&
                        !document.querySelector('#rotom-body-topbar-portal .rotom-ditto-eyes') &&
                        (Date.now() - lastEyeStareBlushTs > 25000) &&
                        typeof window.__rotomPlaySpecialAnim === 'function'
                    ) {
                        lastEyeStareBlushTs = Date.now();
                        window.__rotomPlaySpecialAnim('shy_blush', '', false);
                    }
                }, 2200);
            }
        } else if (eyeStareTimer) {
            clearTimeout(eyeStareTimer);
            eyeStareTimer = 0;
        }
        updateHoverPupils(ev);
        if (!rafId) {
            rafId = requestAnimationFrame(tick);
        }
    }

    function onClick(ev) {
        lastActivityTs = Date.now();
        if (isSleeping && !sleepDemoTimer) {
            wakeUpRotom('');
        }
        const target = ev.target;
        if (!target || !target.closest) return;
        const plCard = target.closest('.planner-target-card[data-pl-view-key]');
        if (plCard) {
            const viewKey = plCard.getAttribute('data-pl-view-key');
            if (viewKey) {
                const escKey = (window.CSS && CSS.escape) ? CSS.escape(viewKey) : viewKey;
                const hiddenBtn = document.querySelector(`.st-key-${escKey} button`);
                if (hiddenBtn) {
                    ev.preventDefault();
                    hiddenBtn.click();
                    return;
                }
            }
        }
        const pwrBtn = target.closest('.rotom-power-hw-btn');
        if (pwrBtn) {
            const hiddenPwr = document.querySelector('.st-key-btn_power_off button');
            if (hiddenPwr) {
                ev.preventDefault();
                ev.stopPropagation();
                hiddenPwr.click();
                return;
            }
        }
        const TAB_KEYS_ORDER = ['dex', 'hunts', 'lexikon', 'planner', 'stats', 'studio'];
        function launchInstantTabCurtain(tabIdx) {
            const tKey = TAB_KEYS_ORDER[tabIdx];
            if (!tKey) return;
            const cached = (window.__rotomTabCurtainCache || {})[tKey];
            if (!cached) return;
            const oldC = document.getElementById('rotom-body-tab-curtain');
            if (oldC) oldC.remove();
            const wrap = document.createElement('div');
            wrap.innerHTML = cached;
            const el = wrap.firstElementChild;
            if (!el) return;
            el.id = 'rotom-body-tab-curtain';
            el.style.display = '';
            el.style.zIndex = '999984';
            window.__rotomInstantCurtainTs = Date.now();
            window.__rotomTabLockUntil = Date.now() + 1950;
            // Pause briefly? No — append immediately on its own GPU layer before React mounts new DOM!
            document.body.appendChild(el);
            document.body.classList.add('rotom-curtain-playing');
            const myTs = window.__rotomInstantCurtainTs;
            setTimeout(() => {
                const live = document.getElementById('rotom-body-tab-curtain');
                if (live && window.__rotomInstantCurtainTs === myTs) {
                    live.remove();
                    document.body.classList.remove('rotom-curtain-playing');
                }
            }, 1950);
        }

        // Instant 0ms Pokéball sync curtain on Living Dex Status / Sprite Mode / View Mode / Filter-Reset switches
        const clickedDexCtrl = target.closest('.st-key-flt_status button, .st-key-dex_sprite_mode button, .st-key-dex_view_mode button');
        if (clickedDexCtrl && !document.querySelector('div[data-testid="stDialog"]')) {
            const isAlreadySelected = (
                clickedDexCtrl.getAttribute('aria-pressed') === 'true' ||
                clickedDexCtrl.getAttribute('aria-checked') === 'true' ||
                clickedDexCtrl.getAttribute('data-selected') === 'true' ||
                (clickedDexCtrl.getAttribute('kind') || '').includes('Active')
            );
            if (!isAlreadySelected) spawnInstantDexSyncVeil();
        }
        const clickedFltReset = target.closest('.st-key-datadex_filter_bar button');
        if (clickedFltReset && !clickedFltReset.disabled && !document.querySelector('div[data-testid="stDialog"]')) {
            spawnInstantDexSyncVeil();
        }

        // Instant 0ms client-side curtain + eye blink when clicking any main tab button with mouse
        const clickedMainTab = target.closest('.st-key-main_nav_tab button');
        if (clickedMainTab) {
            const isTabSelected = (
                clickedMainTab.getAttribute('aria-pressed') === 'true' ||
                clickedMainTab.getAttribute('aria-checked') === 'true' ||
                clickedMainTab.getAttribute('data-selected') === 'true' ||
                (clickedMainTab.getAttribute('kind') || '').includes('Primary')
            );
            const allBtns = Array.from(document.querySelectorAll('.st-key-main_nav_tab button'));
            const idx = allBtns.indexOf(clickedMainTab);
            if (!isTabSelected) triggerInstantTabEyeBlink();
            if (idx >= 0) launchInstantTabCurtain(idx);
        }

        // Immediately dismiss any stale main-page bubble when opening a Pokédex entry card
        const openedCard = target.closest('.card, .list-row, .box-slot, .fam-card, .vitrine-card');
        if (openedCard && !document.querySelector('div[data-testid="stDialog"]')) {
            const oldB = document.getElementById('rotom-js-speech-bubble');
            if (oldB) oldB.remove();
        }
        const karpBtn = target.closest('.rotom-karp-splash-btn');
        if (karpBtn) {
            const dlg = karpBtn.closest('div[data-testid="stDialog"]') || document;
            const sps = dlg.querySelectorAll('img[src*="129"]');
            sps.forEach((sp) => {
                sp.classList.remove('karp-splash-active');
                void sp.offsetWidth;
                sp.classList.add('karp-splash-active');
                setTimeout(() => sp.classList.remove('karp-splash-active'), 1120);
            });
            const kMsgs = [
                'Karpador setzt Platscher ein… aber nichts passiert!',
                'Platscher! Sehr beeindruckend… also für einen Fisch auf trockenem Boden.',
                'Bzzzt! Wasser-Spritzer auf meinem Display! …Es passiert absolut gar nichts.',
                'Noch 19 Level bis Garados! Bis dahin: fröhliches Planschen!',
                'Karpador hüpft hoch… landet wieder… 10/10 Stilpunkte, 0 Schaden!',
            ];
            const lastKm = window.__rotomLastKarpMsg || '';
            const kPool = kMsgs.filter((m) => m !== lastKm);
            const kPick = kPool[Math.floor(Math.random() * kPool.length)];
            window.__rotomLastKarpMsg = kPick;
            if (typeof showRotomBubble === 'function') {
                showRotomBubble(kPick, 'modal-instant');
            }
            return;
        }
        const hit = target.closest('.rotom-eyes-center, .rotom-eyes-svg');
        if (hit) {
            const dittoSvg = (hit.classList && hit.classList.contains('rotom-ditto-eyes'))
                ? hit
                : hit.querySelector('.rotom-ditto-eyes');
            if (dittoSvg) {
                ev.preventDefault();
                ev.stopPropagation();
                dittoSvg.classList.remove('is-poked');
                void dittoSvg.offsetWidth;
                dittoSvg.classList.add('is-poked');
                // Briefly squeeze Ditto's dot eyes into cute flat dashes (–  –)
                const core = dittoSvg.querySelector('.rotom-iris-core');
                if (core && !core.dataset.preDashHtml) {
                    core.dataset.preDashHtml = core.innerHTML;
                    core.innerHTML =
                        '<line x1="35" y1="19" x2="45" y2="19" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>' +
                        '<line x1="73" y1="19" x2="83" y2="19" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>';
                    setTimeout(() => {
                        if (core.dataset.preDashHtml) {
                            core.innerHTML = core.dataset.preDashHtml;
                            delete core.dataset.preDashHtml;
                        }
                    }, 520);
                }
                setTimeout(() => dittoSvg.classList.remove('is-poked'), 720);
                const dPokes = [
                    'Blobb!! Hey, nicht so fest drücken — ich verlier sonst meine Rotom-Form!',
                    'Bzzzt… ich meine… Autsch! Meine echten Glasaugen sind gar nicht weich!',
                    'Wabbel… äh, piep! Bitte nicht in die Sensor-Punkte pieksen!',
                    'Hiii! Wenn du weiterdrückst, rutscht mein Gesicht gleich zur Seite!',
                    'Blobb-bzzzt! Hey, das kitzelt an meinem… äh… Display!',
                    'Keine Panik, mein Gehäuse ist nur kurz… elastisch! Alles planmäßig!',
                ];
                const lastDp = window.__dittoLastPokeMsg || '';
                const dpPool = dPokes.filter((m) => m !== lastDp);
                const dpPick = dpPool[Math.floor(Math.random() * dpPool.length)];
                window.__dittoLastPokeMsg = dpPick;
                if (typeof showRotomBubble === 'function') {
                    showRotomBubble(dpPick, hit.closest('div[data-testid="stDialog"]') ? 'modal-instant' : '');
                }
                return;
            }
            const inDialog = !!hit.closest('div[data-testid="stDialog"]');
            if (inDialog) {
                // Keep the Pokédex Entry modal & topbar 100% solid and open (no overload opacity flicker, no Streamlit rerun).
                const rPokes = [
                    'Heey!! Nicht in die Augen pieksen, ich scanne gerade! Bzzzt!',
                    'Bzzzt! Aua! Lass mir kurz meine Scan-Optik in Ruhe!',
                    'Piek mich nicht an, sonst vertausch ich noch die Basiswerte! Bzzzt!',
                    'Huch!! Reflex-Test bestanden — alles auf 100 %!',
                ];
                const rLast = window.__rotomLastDlgPokeMsg || '';
                const rPool = rPokes.filter((m) => m !== rLast);
                const rPick = rPool[Math.floor(Math.random() * rPool.length)];
                window.__rotomLastDlgPokeMsg = rPick;
                hit.classList.remove('shock-a', 'shock-b');
                void hit.offsetWidth;
                hit.classList.add('shock-a');
                setTimeout(() => hit.classList.remove('shock-a'), 700);
                if (typeof showRotomBubble === 'function') {
                    showRotomBubble(rPick, 'modal-instant');
                }
                return;
            }
            if (eyeStareTimer) {
                clearTimeout(eyeStareTimer);
                eyeStareTimer = 0;
            }
            const now = Date.now();
            window.__rotomPokeTimes = (window.__rotomPokeTimes || []).filter((t) => now - t < 2500);
            window.__rotomPokeTimes.push(now);
            if (window.__rotomPokeTimes.length >= 3) {
                window.__rotomPokeTimes = [];
                const overloadMsgs = [
                    'BZZZ-Z-Z-Z— ÜBERLADUNG!! System-Neustart! Hör auf, mir 3× hintereinander in die Augen zu pieksen!!',
                    'KURZSCHLUSS!! 999.999 VOLT!! Meine Schaltkreise schmelzen — Finger weg von meinen Pupillen!! ⚡',
                    'ERROR 404: GEDULD NICHT GEFUNDEN! Bzzzt— einmal pieksen reicht völlig!!',
                    'WARNUNG: ROTOM-KERN ÜBERHITZT!! Gleich lösche ich… nein, dein Living Dex bleibt sicher! Aber HÖR AUF! ⚡',
                    'BZZT-KRZZT!! Willst du testen, wie viel Strom ein Rotom Dex abgeben kann?! 3× ist eindeutig zu viel!!',
                    'SYSTEM-REBOOT… 3… 2… 1… Puh! Mach das nochmal und ich verstecke deinen Schillerpin! Bzzzt!',
                    'ALARMSTUFE ROTOM!! Hochspannung auf dem Display — ich bin ein High-Tech-Pokédex, kein Buzzer!! ⚡',
                    'BZZZ-ZAP!! Aua!! Meine Augen sind doch kein Shiny-Reset-Knopf!!',
                    'ÜBERSPANNUNG ERKANNT!! Schaltkreise neu kalibriert — das nächste Mal gibt’s einen Donnerblitz zurück! ⚡',
                    'KRZZZT!! Ich sehe gerade 1.025 Shinys gleichzeitig… okay, wieder normal! Bitte nicht mehr so oft pieksen!',
                ];
                const lastOv = window.__rotomLastOverloadMsg || '';
                const ovPool = overloadMsgs.filter((m) => m !== lastOv);
                const ovPick = ovPool[Math.floor(Math.random() * ovPool.length)];
                window.__rotomLastOverloadMsg = ovPick;
                window.__rotomPlaySpecialAnim('overload', ovPick, false);
                return;
            }
            if (typeof window.__rotomEyePokeTrigger === 'function') {
                window.__rotomEyePokeTrigger();
            }
            return;
        }
        // Instant 0ms Rotom comment when opening compact Filter / Settings icon popovers
        const popBtn = target.closest('[data-testid="stPopover"] button');
        if (popBtn) {
            const isOpening = popBtn.getAttribute('aria-expanded') !== 'true';
            if (isOpening) {
                const txt = (popBtn.textContent || '') + ' ' + (popBtn.getAttribute('aria-label') || '');
                const inNav = !!popBtn.closest('.st-key-pop_settings');
                if (inNav || txt.includes('settings')) {
                    const opts = [
                        'System-Einstellungen offen — Skins, Sprache & CSV-Backup an einem Ort!',
                        'Rotom-OS-Konsole bereit! Probier doch mal einen neuen Rotom-Skin aus!',
                        'Schaltzentrale aktiv — vergiss ab und zu ein CSV-Backup deiner Sammlung nicht!',
                    ];
                    setTimeout(() => showQuickBubble(opts[Math.floor(Math.random() * opts.length)]), 30);
                } else {
                    const opts = [
                        'Filter-Konsole offen — wonach suchen wir heute? Region, Typ oder Legendäre?',
                        'Scanner-Filter bereit! Kombiniere Regionen, Typen, Formen oder Fang-Methoden!',
                        'Zeit, das Netz enger zu ziehen — stell dir deinen Wunsch-Filter zusammen!',
                    ];
                    setTimeout(() => showQuickBubble(opts[Math.floor(Math.random() * opts.length)]), 30);
                }
            }
        }
    }

    const CMDK_TABS = [
        { k: 'dex', label: 'Living Dex', hint: 'TAB' },
        { k: 'hunts', label: 'Hunts', hint: 'TAB' },
        { k: 'lexikon', label: 'Lexikon', hint: 'TAB' },
        { k: 'planner', label: 'Planer', hint: 'TAB' },
        { k: 'stats', label: 'Statistik', hint: 'TAB' },
        { k: 'studio', label: 'Studio', hint: 'TAB' },
    ];
    const CMDK_CATS = [
        { k: 'all', label: 'Alle' },
        { k: 'tabs', label: 'Tabs' },
        { k: 'filters', label: 'Filter' },
        { k: 'poke', label: 'Pokémon' },
        { k: 'move', label: 'Attacken' },
        { k: 'ability', label: 'Fähigkeiten' },
        { k: 'item', label: 'Items' },
    ];
    const CMDK_QUIPS = [
        'Bzzzt! Wonach suchst du denn genau? Pokémon, Attacke, Item, Tab oder Filter — ich helf dir sofort!',
        'Auf Abruf bereit! Egal ob Pokémon, Fähigkeit, Sandwich-Rezept oder Filter — tipp einfach los!',
        'Schnellsuche aktiv! Ich hab 1.025 Pokémon, 920 Attacken, 315 Fähigkeiten & 2.185 Items im Kopf!',
        'Wonach soll ich suchen? Mit Tab kannst du oben direkt zwischen den Kategorien wechseln! Bzzzt!',
        'Cmd+K! Clever! Such direkt nach einem Untertab, Typ-Filter oder deiner Lieblings-Attacke!',
        'Brauchst du Hilfe beim Finden? Nenn mir einfach einen Namen, eine Dex-Nr. oder eine Filteroption!',
        'Huiii, direkt hierher geflogen! Welches Pokémon, Item oder welchen Tab darf ich dir öffnen?',
        'Scanner im Turbo-Modus! Escape bringt mich wieder zurück in meine Leiste!',
    ];

    function closeCmdK() {
        const bd = document.getElementById('rotom-cmdk-backdrop');
        const gd = document.getElementById('rotom-cmdk-guide');
        if (bd) {
            if (bd.classList.contains('is-closing')) return;
            bd.classList.add('is-closing');
            setTimeout(() => bd.remove(), 350);
        }
        if (gd) {
            // Smoothly fly Rotom back up to the topbar
            const portal = document.getElementById('rotom-body-topbar-portal');
            const rect = portal ? portal.getBoundingClientRect() : { left: window.innerWidth / 2, top: 40, width: 0 };
            const tx = rect.left + rect.width / 2 - 79;
            const ty = rect.top + 4;
            gd.classList.add('is-closing');
            gd.style.opacity = '0';
            gd.style.transform = `translate(${tx}px, ${ty}px) scale(0.42)`;
            setTimeout(() => gd.remove(), 500);
        }
        // Smoothly bring Rotom's topbar eyes back right as Rotom lands inside the bar
        setTimeout(() => {
            window.__rotomIsOut = false;
            document.querySelectorAll('.fx-rotom-away').forEach((b) => b.classList.remove('fx-rotom-away'));
            document.querySelectorAll('.rotom-eyes-svg.fx-departed').forEach((e) => e.classList.remove('fx-departed'));
        }, 260);
    }

    function openCmdK() {
        if (document.getElementById('rotom-cmdk-backdrop')) {
            closeCmdK();
            return;
        }
        // Hide topbar Rotom eyes cleanly while Rotom visits the search bar
        window.__rotomIsOut = true;
        const portal = document.getElementById('rotom-body-topbar-portal');
        if (portal) portal.classList.add('fx-rotom-away');
        document.querySelectorAll('.rotom-eyes-svg').forEach((e) => e.classList.add('fx-departed'));

        const bd = document.createElement('div');
        bd.id = 'rotom-cmdk-backdrop';
        bd.innerHTML =
            '<div class="cmdk-shell" role="dialog" aria-label="Schnellsuche">' +
            '<div class="cmdk-input-row">' +
            '<span class="cmdk-kbd">⌘K</span>' +
            '<input id="rotom-cmdk-input" type="text" placeholder="Pokémon, Tab, Attacke, Fähigkeit, Item oder Filter suchen…" autocomplete="off" />' +
            '<span class="cmdk-kbd">ESC</span>' +
            '</div>' +
            '<div class="cmdk-cats" id="rotom-cmdk-cats">' +
            CMDK_CATS.map((c) => `<button type="button" class="cmdk-cat-btn${c.k === 'all' ? ' is-active' : ''}" data-cat="${c.k}">${c.label}</button>`).join('') +
            '</div>' +
            '<div class="cmdk-results" id="rotom-cmdk-results"></div>' +
            '</div>';
        document.body.appendChild(bd);

        // Spawn animated 3D Rotom flying smoothly from the topbar to beside the search bar
        const isShinyRotom = Math.random() < 0.05;
        const spriteSrc = isShinyRotom ? ROTOM_ANIM_ASSETS.shiny : ROTOM_ANIM_ASSETS.normal;
        const lastQ = window.__cmdkLastQuip || '';
        const qPool = CMDK_QUIPS.filter((m) => m !== lastQ);
        const qPick = isShinyRotom
            ? 'Bzzzt… schau mal, ich funkel heute! Wonach suchst du denn genau?'
            : qPool[Math.floor(Math.random() * qPool.length)];
        window.__cmdkLastQuip = qPick;

        const guide = document.createElement('div');
        guide.id = 'rotom-cmdk-guide';
        guide.innerHTML =
            `<img src="${spriteSrc}" alt="Rotom" style="width:158px;height:auto;filter:drop-shadow(0 12px 26px rgba(0,0,0,0.68));" />` +
            `<div class="cmdk-guide-bubble"><span class="cmdk-guide-tag">ROTOM · SUCHE</span><div>${qPick}</div></div>`;
        const startRect = portal ? portal.getBoundingClientRect() : { left: window.innerWidth / 2, top: 44, width: 0 };
        const startX = startRect.left + startRect.width / 2 - 79;
        const startY = startRect.top + 4;
        guide.style.left = '0px';
        guide.style.top = '0px';
        guide.style.opacity = '0';
        guide.style.transform = `translate(${startX}px, ${startY}px) scale(0.48)`;
        document.body.appendChild(guide);

        requestAnimationFrame(() => {
            requestAnimationFrame(() => {
                const shell = bd.querySelector('.cmdk-shell');
                const sr = shell ? shell.getBoundingClientRect() : { left: window.innerWidth / 2 - 280, top: 158 };
                const targetX = Math.max(28, sr.left - 278);
                const targetY = Math.max(132, sr.top - 22);
                guide.style.opacity = '1';
                guide.style.transform = `translate(${targetX}px, ${targetY}px) scale(1)`;
            });
        });

        const inp = document.getElementById('rotom-cmdk-input');
        const resBox = document.getElementById('rotom-cmdk-results');
        const catsBox = document.getElementById('rotom-cmdk-cats');
        let curMatches = [];
        let activeIdx = 0;
        let activeCat = 'all';

        function escHtml(s) {
            return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
        }

        function jumpToTab(tabIdx) {
            const tabBtns = Array.from(document.querySelectorAll('.st-key-main_nav_tab button'));
            if (tabBtns[tabIdx]) tabBtns[tabIdx].click();
        }

        function runItem(item) {
            closeCmdK();
            if (!item) return;
            if (item.kind === 'poke') {
                const applyToDex = () => {
                    const dexInp = document.querySelector('input[aria-label="Suche"], input[aria-label="Search"]');
                    if (dexInp) {
                        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                        if (setter) setter.call(dexInp, item.de);
                        else dexInp.value = item.de;
                        dexInp.dispatchEvent(new Event('input', { bubbles: true }));
                        if (typeof window.__rotomApplyLiveFilter === 'function') {
                            window.__rotomApplyLiveFilter(item.de, window.__rotomActiveGridRoot);
                        }
                    }
                };
                const existingInp = document.querySelector('input[aria-label="Suche"], input[aria-label="Search"]');
                if (!existingInp) {
                    jumpToTab(0);
                    setTimeout(applyToDex, 420);
                } else {
                    applyToDex();
                }
                return;
            }
            if (item.kind === 'tab' && typeof item.tabIdx === 'number' && !item.nav) {
                jumpToTab(item.tabIdx);
                return;
            }
            if (typeof window.__rotomCmdkNavTrigger === 'function') {
                if (item.kind === 'tab') {
                    window.__rotomCmdkNavTrigger({ kind: 'tab', nav: item.nav });
                } else if (item.kind === 'subtab') {
                    window.__rotomCmdkNavTrigger({ kind: 'subtab', nav: item.nav, sub: item.sub });
                } else if (item.kind === 'filter') {
                    window.__rotomCmdkNavTrigger({ kind: 'filter', op: item.op, val: item.val });
                } else if (item.kind === 'move') {
                    window.__rotomCmdkNavTrigger({ kind: 'move', q: item.de });
                } else if (item.kind === 'ability') {
                    window.__rotomCmdkNavTrigger({ kind: 'ability', id: item.id, q: item.de });
                } else if (item.kind === 'item') {
                    window.__rotomCmdkNavTrigger({ kind: 'item', q: item.de });
                }
            }
        }

        function scoreMatch(q, de, en, extra) {
            if (!q) return 1;
            const d = (de || '').toLowerCase();
            const e = (en || '').toLowerCase();
            const x = (extra || '').toLowerCase();
            if (d === q || e === q) return 100;
            if (d.startsWith(q) || e.startsWith(q)) return 80;
            if (d.includes(q) || e.includes(q)) return 55;
            if (x && x.includes(q)) return 28;
            return 0;
        }

        function renderList(raw) {
            const q = (raw || '').trim().toLowerCase();
            const qNum = /^#?\d+$/.test(q) ? parseInt(q.replace('#', ''), 10) : null;
            const bundle = window.__rotomQuickBundle || null;
            const pokeSrc = (bundle && Array.isArray(bundle.p)) ? bundle.p : (window.__rotomQuickIdx || []);
            const tabSrc = (bundle && Array.isArray(bundle.tabs))
                ? bundle.tabs
                : CMDK_TABS.map((t, i) => ({ kind: 'tab', nav: t.k, tabIdx: i, label: t.label, hint: t.hint, kw: '' }));
            const fltSrc = (bundle && Array.isArray(bundle.filters)) ? bundle.filters : [];
            const moveSrc = (bundle && Array.isArray(bundle.m)) ? bundle.m : [];
            const abSrc = (bundle && Array.isArray(bundle.a)) ? bundle.a : [];
            const itemSrc = (bundle && Array.isArray(bundle.i)) ? bundle.i : [];

            const wantAll = activeCat === 'all';
            const results = [];

            const pushScored = (arr, maxN, mapper) => {
                if (!q) {
                    arr.slice(0, maxN).forEach((el) => results.push(mapper(el, 1)));
                    return;
                }
                const scored = [];
                for (let i = 0; i < arr.length; i++) {
                    const m = mapper(arr[i], 0);
                    if (m._s > 0) scored.push(m);
                }
                scored.sort((a, b) => b._s - a._s);
                for (let i = 0; i < Math.min(maxN, scored.length); i++) results.push(scored[i]);
            };

            if (wantAll || activeCat === 'tabs') {
                pushScored(tabSrc, wantAll ? (q ? 5 : 6) : 20, (t) => ({
                    kind: t.kind || 'tab',
                    nav: t.nav,
                    sub: t.sub || '',
                    tabIdx: t.tabIdx,
                    label: t.label,
                    hint: t.hint,
                    _s: scoreMatch(q, t.label, t.hint, t.kw),
                }));
            }
            if (wantAll || activeCat === 'filters') {
                pushScored(fltSrc, wantAll ? (q ? 5 : 4) : 22, (f) => ({
                    kind: 'filter',
                    op: f.op,
                    val: f.val,
                    label: f.label,
                    hint: f.hint,
                    _s: scoreMatch(q, f.label, f.val, f.kw),
                }));
            }
            if (wantAll || activeCat === 'poke') {
                pushScored(pokeSrc, wantAll ? (q ? 6 : 4) : 18, (p) => {
                    let s = scoreMatch(q, p.de, p.en, '');
                    if (qNum !== null && p.n === qNum) s = 110;
                    return { kind: 'poke', n: p.n, de: p.de, en: p.en, s: p.s, _s: s };
                });
            }
            if (wantAll || activeCat === 'move') {
                pushScored(moveSrc, wantAll ? (q ? 4 : 0) : 18, (m) => ({
                    kind: 'move',
                    de: m.de,
                    en: m.en,
                    t: m.t,
                    c: m.c,
                    _s: scoreMatch(q, m.de, m.en, m.t + ' ' + m.c),
                }));
            }
            if (wantAll || activeCat === 'ability') {
                pushScored(abSrc, wantAll ? (q ? 4 : 0) : 18, (a) => ({
                    kind: 'ability',
                    id: a.id,
                    de: a.de,
                    en: a.en,
                    _s: scoreMatch(q, a.de, a.en, ''),
                }));
            }
            if (wantAll || activeCat === 'item') {
                pushScored(itemSrc, wantAll ? (q ? 4 : 0) : 18, (it) => ({
                    kind: 'item',
                    de: it.de,
                    en: it.en,
                    g: it.g,
                    s: it.s,
                    _s: scoreMatch(q, it.de, it.en, it.g),
                }));
            }

            if (q) {
                results.sort((a, b) => b._s - a._s);
            }
            curMatches = results.slice(0, 18);
            activeIdx = 0;
            if (!curMatches.length) {
                resBox.innerHTML = '<div class="cmdk-empty">Kein Treffer — probier einen anderen Begriff oder eine andere Kategorie (Tab)!</div>';
                return;
            }
            resBox.innerHTML = curMatches.map((m, i) => {
                const act = i === activeIdx ? ' is-active' : '';
                if (m.kind === 'tab' || m.kind === 'subtab') {
                    return `<div class="cmdk-item${act}" data-i="${i}">` +
                        `<span class="cmdk-cat-pill is-tab">TAB</span>` +
                        `<span class="cmdk-item-title">${escHtml(m.label)}</span>` +
                        `<span class="cmdk-item-sub">${escHtml(m.hint)}</span></div>`;
                }
                if (m.kind === 'filter') {
                    return `<div class="cmdk-item${act}" data-i="${i}">` +
                        `<span class="cmdk-cat-pill is-filter">FLT</span>` +
                        `<span class="cmdk-item-title">${escHtml(m.label)}</span>` +
                        `<span class="cmdk-item-sub">${escHtml(m.hint)}</span></div>`;
                }
                if (m.kind === 'move') {
                    return `<div class="cmdk-item${act}" data-i="${i}">` +
                        `<span class="cmdk-cat-pill is-move">ATK</span>` +
                        `<span class="cmdk-item-title">${escHtml(m.de)}</span>` +
                        `<span class="cmdk-item-sub">${escHtml(m.t)} · ${escHtml(m.c)}</span></div>`;
                }
                if (m.kind === 'ability') {
                    return `<div class="cmdk-item${act}" data-i="${i}">` +
                        `<span class="cmdk-cat-pill is-ability">FÄH</span>` +
                        `<span class="cmdk-item-title">${escHtml(m.de)}</span>` +
                        `<span class="cmdk-item-sub">${escHtml(m.en)}</span></div>`;
                }
                if (m.kind === 'item') {
                    const imgHtml = m.s ? `<img class="cmdk-item-img is-item" src="${escHtml(m.s)}" alt="" loading="lazy" />` : `<span class="cmdk-cat-pill is-item">ITM</span>`;
                    return `<div class="cmdk-item${act}" data-i="${i}">` +
                        `${imgHtml}` +
                        `<span class="cmdk-item-title">${escHtml(m.de)}</span>` +
                        `<span class="cmdk-item-sub">${escHtml(m.g)}</span></div>`;
                }
                const numStr = '#' + String(m.n).padStart(4, '0');
                return `<div class="cmdk-item${act}" data-i="${i}">` +
                    `<img class="cmdk-item-img" src="${escHtml(m.s)}" alt="" loading="lazy" />` +
                    `<span class="cmdk-item-title">${escHtml(m.de)}</span>` +
                    `<span class="cmdk-item-sub">${numStr}</span></div>`;
            }).join('');
            resBox.querySelectorAll('.cmdk-item').forEach((row) => {
                row.addEventListener('click', () => runItem(curMatches[parseInt(row.dataset.i, 10)]));
            });
        }

        function setCat(catKey) {
            activeCat = catKey;
            if (catsBox) {
                catsBox.querySelectorAll('.cmdk-cat-btn').forEach((b) => {
                    b.classList.toggle('is-active', b.dataset.cat === catKey);
                });
            }
            renderList(inp.value);
            if (inp) inp.focus();
        }

        function updateHighlight() {
            resBox.querySelectorAll('.cmdk-item').forEach((row, i) => {
                row.classList.toggle('is-active', i === activeIdx);
                if (i === activeIdx) row.scrollIntoView({ block: 'nearest' });
            });
        }

        if (catsBox) {
            catsBox.querySelectorAll('.cmdk-cat-btn').forEach((b) => {
                b.addEventListener('click', () => setCat(b.dataset.cat));
            });
        }

        renderList('');
        setTimeout(() => inp && inp.focus(), 30);

        inp.addEventListener('input', () => renderList(inp.value));
        inp.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') { e.preventDefault(); closeCmdK(); return; }
            if (e.key === 'Tab') {
                e.preventDefault();
                const ci = CMDK_CATS.findIndex((c) => c.k === activeCat);
                const next = CMDK_CATS[(ci + (e.shiftKey ? -1 : 1) + CMDK_CATS.length) % CMDK_CATS.length];
                setCat(next.k);
                return;
            }
            if (e.key === 'ArrowDown' && curMatches.length) {
                e.preventDefault();
                activeIdx = (activeIdx + 1) % curMatches.length;
                updateHighlight();
            } else if (e.key === 'ArrowUp' && curMatches.length) {
                e.preventDefault();
                activeIdx = (activeIdx - 1 + curMatches.length) % curMatches.length;
                updateHighlight();
            } else if (e.key === 'Enter' && curMatches.length) {
                e.preventDefault();
                runItem(curMatches[activeIdx]);
            }
        });
        bd.addEventListener('click', (e) => {
            if (e.target === bd) closeCmdK();
        });
    }

    let arrowScrollDir = 0;
    let arrowScrollStartTs = 0;
    let arrowScrollLastTs = 0;
    let arrowScrollRaf = 0;

    function findScrollContainer(dlg) {
        if (dlg) {
            const cands = [dlg.querySelector('[role="dialog"]'), dlg].filter(Boolean);
            for (let i = 0; i < cands.length; i++) {
                if (cands[i].scrollHeight > cands[i].clientHeight + 2) return cands[i];
            }
            return cands[0] || dlg;
        }
        const cands = [
            document.querySelector('[data-testid="stMain"]'),
            document.querySelector('section.main'),
            document.querySelector('[data-testid="stAppViewContainer"]'),
            document.scrollingElement,
            document.documentElement,
        ].filter(Boolean);
        for (let i = 0; i < cands.length; i++) {
            const el = cands[i];
            if (el.scrollHeight > el.clientHeight + 4 && getComputedStyle(el).overflowY !== 'hidden') {
                return el;
            }
        }
        return window;
    }

    function stopArrowScroll() {
        arrowScrollDir = 0;
        if (arrowScrollRaf) {
            cancelAnimationFrame(arrowScrollRaf);
            arrowScrollRaf = 0;
        }
    }

    function stepArrowScroll(now) {
        if (!arrowScrollDir) {
            arrowScrollRaf = 0;
            return;
        }
        const heldMs = now - arrowScrollStartTs;
        if (heldMs >= 180) {
            const dt = Math.min(0.05, Math.max(0.004, (now - arrowScrollLastTs) / 1000));
            const ramp = Math.min(1, (heldMs - 180) / 450);
            const speed = 650 + 700 * ramp;
            const px = arrowScrollDir * speed * dt;
            const sc = findScrollContainer(document.querySelector('div[data-testid="stDialog"]'));
            if (sc === window) {
                window.scrollBy(0, px);
            } else if (sc) {
                sc.scrollTop += px;
            }
        }
        arrowScrollLastTs = now;
        arrowScrollRaf = requestAnimationFrame(stepArrowScroll);
    }

    function onKeyUp(ev) {
        if ((ev.code === 'ArrowUp' && arrowScrollDir === -1) || (ev.code === 'ArrowDown' && arrowScrollDir === 1)) {
            stopArrowScroll();
        }
    }

    function onKeyDown(ev) {
        lastActivityTs = Date.now();
        // Global Cmd+K / Ctrl+K quick search from everywhere in the app!
        if ((ev.metaKey || ev.ctrlKey) && (ev.key === 'k' || ev.key === 'K')) {
            ev.preventDefault();
            ev.stopPropagation();
            if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
            if (isSleeping && !sleepDemoTimer) {
                isSleeping = false;
                clearSpecialFx();
                cancelActiveSpeechBubble();
            }
            openCmdK();
            return;
        }
        if (isSleeping && !sleepDemoTimer && !['Meta', 'Control', 'Shift', 'Alt'].includes(ev.key)) {
            wakeUpRotom('');
        }
        if (ev.key === 'Escape' && document.getElementById('rotom-cmdk-backdrop')) {
            ev.preventDefault();
            closeCmdK();
            return;
        }
        const active = document.activeElement;
        const activeLbl = active && active.getAttribute ? (active.getAttribute('aria-label') || '') : '';
        if (active && active.tagName === 'INPUT' && (activeLbl === 'Suche' || activeLbl === 'Search') && ev.key === 'Enter') {
            ev.preventDefault();
            ev.stopPropagation();
            if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
            return;
        }
        const isTyping = active && (
            ['INPUT', 'TEXTAREA', 'SELECT'].includes((active.tagName || '').toUpperCase())
            || active.isContentEditable
        );
        if (isTyping) return;

        // Smooth vertical scrolling with ArrowUp / ArrowDown (main view & open Pokédex modal)
        const dlg = document.querySelector('div[data-testid="stDialog"]');
        if ((ev.code === 'ArrowUp' || ev.code === 'ArrowDown') && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
            const activeRole = active && active.getAttribute ? (active.getAttribute('role') || '') : '';
            const blockedRoles = ['slider', 'spinbutton', 'combobox', 'listbox', 'option', 'menu', 'menuitem'];
            if (
                document.getElementById('rotom-cmdk-backdrop') ||
                document.querySelector('[role="listbox"], [role="menu"]') ||
                blockedRoles.includes(activeRole)
            ) {
                return;
            }
            ev.preventDefault();
            ev.stopPropagation();
            if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
            const dir = ev.code === 'ArrowDown' ? 1 : -1;
            if (!ev.repeat) {
                const sc = findScrollContainer(dlg);
                if (sc === window) {
                    window.scrollBy({ top: dir * 130, behavior: 'smooth' });
                } else if (sc && typeof sc.scrollBy === 'function') {
                    sc.scrollBy({ top: dir * 130, behavior: 'smooth' });
                } else if (sc) {
                    sc.scrollTop += dir * 130;
                }
                arrowScrollDir = dir;
                arrowScrollStartTs = performance.now();
                arrowScrollLastTs = arrowScrollStartTs;
                if (arrowScrollRaf) cancelAnimationFrame(arrowScrollRaf);
                arrowScrollRaf = requestAnimationFrame(stepArrowScroll);
            } else {
                arrowScrollDir = dir;
                if (!arrowScrollRaf) {
                    arrowScrollLastTs = performance.now();
                    arrowScrollRaf = requestAnimationFrame(stepArrowScroll);
                }
            }
            return;
        }

        // Inside open Pokédex Entry Modal: ArrowLeft / ArrowRight jumps to previous / next entry
        if (dlg && (ev.code === 'ArrowLeft' || ev.code === 'ArrowRight')) {
            const sel = ev.code === 'ArrowLeft'
                ? '.st-key-dlg_nav_prev button'
                : '.st-key-dlg_nav_next button';
            const btn = dlg.querySelector(sel);
            if (btn) {
                ev.preventDefault();
                btn.click();
            }
            return;
        }
        // Inside open Pokédex Entry Modal: Spacebar increments active hunt encounter (+1)
        if (dlg && ev.code === 'Space' && !ev.repeat) {
            const incBtn = dlg.querySelector('.st-key-dlg_hunt_inc button');
            if (incBtn && !incBtn.disabled) {
                ev.preventDefault();
                ev.stopPropagation();
                if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
                const cntEl = dlg.querySelector('.dlg-hunt-count');
                if (cntEl) {
                    const curVal = parseInt(cntEl.dataset.val || '0', 10) || 0;
                    const nextVal = curVal + 1;
                    cntEl.dataset.val = String(nextVal);
                    cntEl.textContent = nextVal.toLocaleString('de-DE');
                    cntEl.classList.remove('is-pop');
                    void cntEl.offsetWidth;
                    cntEl.classList.add('is-pop');
                }
                incBtn.click();
                return;
            }
        }

        // Outside modal: ArrowLeft / ArrowRight switches between the 6 main tabs (with wrap-around!)
        // Block key-repeat & enforce cooldown until the previous tab load + animation have fully finished
        // (prevents Streamlit "Cached ForwardMsg MISS" when holding down an arrow key!)
        if (!dlg && (ev.code === 'ArrowLeft' || ev.code === 'ArrowRight')) {
            if (ev.repeat) {
                ev.preventDefault();
                return;
            }
            const nowTs = Date.now();
            if (nowTs < (window.__rotomTabLockUntil || 0) || document.getElementById('rotom-body-tab-curtain')) {
                ev.preventDefault();
                return;
            }
            const tabBtns = Array.from(document.querySelectorAll('.st-key-main_nav_tab button'));
            if (tabBtns.length >= 2) {
                let curIdx = tabBtns.findIndex((b) =>
                    b.getAttribute('aria-pressed') === 'true' ||
                    b.getAttribute('aria-checked') === 'true' ||
                    b.getAttribute('data-selected') === 'true' ||
                    (b.getAttribute('kind') || '').includes('Primary')
                );
                if (curIdx < 0) curIdx = 0;
                const step = ev.code === 'ArrowRight' ? 1 : -1;
                const nextIdx = (curIdx + step + tabBtns.length) % tabBtns.length;
                window.__rotomTabLockUntil = nowTs + 1950;
                triggerInstantTabEyeBlink();
                const _tk = ['dex', 'hunts', 'lexikon', 'planner', 'stats', 'studio'][nextIdx];
                const _cc = _tk && (window.__rotomTabCurtainCache || {})[_tk];
                if (_cc) {
                    const _old = document.getElementById('rotom-body-tab-curtain');
                    if (_old) _old.remove();
                    const _w = document.createElement('div');
                    _w.innerHTML = _cc;
                    const _el = _w.firstElementChild;
                    if (_el) {
                        _el.id = 'rotom-body-tab-curtain';
                        _el.style.display = '';
                        _el.style.zIndex = '999984';
                        window.__rotomInstantCurtainTs = Date.now();
                        document.body.appendChild(_el);
                        const _myTs = window.__rotomInstantCurtainTs;
                        setTimeout(() => {
                            const _live = document.getElementById('rotom-body-tab-curtain');
                            if (_live && window.__rotomInstantCurtainTs === _myTs) _live.remove();
                        }, 1950);
                    }
                }
                ev.preventDefault();
                // Slight 24ms yield so the GPU curtain paints its first frame cleanly BEFORE Streamlit starts churning!
                setTimeout(() => tabBtns[nextIdx].click(), 24);
                return;
            }
        }

        if (ev.code !== 'Space' || ev.repeat) return;
        const hid = window.__rotomSpaceHuntId;
        if (!hid) return;
        if (dlg) return;
        ev.preventDefault();
        if (typeof window.__rotomSpaceTrigger === 'function') window.__rotomSpaceTrigger(hid);
    }

    function tick(now) {
        rafId = 0;
        if (window.__rotomIsOut) return;
        const svgs = document.querySelectorAll('.rotom-eyes-svg');
        const active = (now - lastMoveTs) < 3400;

        if (!svgs.length) {
            if (active) rafId = requestAnimationFrame(tick);
            return;
        }

        let needsMore = active;
        svgs.forEach((svg) => {
            if (svg.closest('.rotom-src-hidden')) return;
            const rect = svg.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) return;

            let tx = 0;
            let ty = 0;
            if (active) {
                const cx = rect.left + rect.width / 2;
                const cy = rect.top + rect.height / 2;
                const dx = mouseX - cx;
                const dy = mouseY - cy;
                const dist = Math.hypot(dx, dy) || 1;
                const strength = Math.min(1, dist / 260);
                tx = (dx / dist) * 4.8 * strength;
                ty = (dy / dist) * 3.6 * strength;
                svg.classList.add('is-tracking');
            } else {
                svg.classList.remove('is-tracking');
            }

            const prevX = parseFloat(svg.dataset.rx || '0');
            const prevY = parseFloat(svg.dataset.ry || '0');
            const nx = prevX + (tx - prevX) * 0.18;
            const ny = prevY + (ty - prevY) * 0.18;

            svg.dataset.rx = nx.toFixed(3);
            svg.dataset.ry = ny.toFixed(3);
            svg.style.setProperty('--rx', nx.toFixed(2) + 'px');
            svg.style.setProperty('--ry', ny.toFixed(2) + 'px');

            if (Math.abs(tx - nx) > 0.04 || Math.abs(ty - ny) > 0.04) {
                needsMore = true;
            }
        });

        if (needsMore) {
            rafId = requestAnimationFrame(tick);
        }
    }

    const DITTO_SVG_HTML =
        '<svg class="rotom-eyes-svg rotom-ditto-eyes" width="236" height="96" viewBox="0 0 118 48" ' +
        'fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Rotom?">' +
        '<g class="rotom-iris-alive"><g class="rotom-iris-core">' +
        '<circle cx="40" cy="19" r="3.0" fill="#181213"/>' +
        '<circle cx="78" cy="19" r="3.0" fill="#181213"/>' +
        '</g></g>' +
        '<path class="rotom-ditto-smile" d="M35 27.5 Q59 33.5 83 27.5" stroke="#181213" stroke-width="2.2" ' +
        'stroke-linecap="round" fill="none"/>' +
        '</svg>';

    function applyLiveDitto(active) {
        const portal = document.getElementById('rotom-body-topbar-portal');
        const hosts = portal ? [portal] : Array.from(document.querySelectorAll('.rotom-chassis-top'));
        hosts.forEach((host) => {
            const idle = host.querySelector('.rotom-eyes-idle');
            if (!idle) return;
            const _liveTag = document.querySelector('#rotom-js-speech-bubble .rotom-speech-tag');
            if (_liveTag) {
                _liveTag.textContent = active ? 'ROTOM? · BZZZT!' : 'ROTOM · BZZZT!';
            }
            if (active && idle.querySelector('.rotom-ditto-eyes')) return;
            if (!active && !idle.dataset.preDittoHtml) return;
            if (idle.__dittoMorphT) { clearTimeout(idle.__dittoMorphT); idle.__dittoMorphT = null; }
            idle.classList.remove('ditto-morph-in');
            idle.classList.add('ditto-morph-out');
            idle.__dittoMorphT = setTimeout(() => {
                idle.__dittoMorphT = null;
                if (active) {
                    if (!idle.dataset.preDittoHtml) idle.dataset.preDittoHtml = idle.innerHTML;
                    idle.innerHTML = DITTO_SVG_HTML;
                } else if (idle.dataset.preDittoHtml) {
                    idle.innerHTML = idle.dataset.preDittoHtml;
                    delete idle.dataset.preDittoHtml;
                }
                idle.classList.remove('ditto-morph-out');
                void idle.offsetWidth;
                idle.classList.add('ditto-morph-in');
                setTimeout(() => idle.classList.remove('ditto-morph-in'), 400);
            }, 190);
        });
    }

    const MISSINGNO_SVG_HTML =
        '<svg class="rotom-eyes-svg rotom-missingno-eyes" width="236" height="96" viewBox="0 0 118 48" ' +
        'fill="none" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">' +
        '<rect x="26" y="10" width="20" height="28" fill="#111827"/>' +
        '<rect x="30" y="14" width="6" height="8" fill="#e5e7eb"/>' +
        '<rect x="36" y="24" width="8" height="10" fill="#22c55e"/>' +
        '<rect x="72" y="10" width="20" height="28" fill="#111827"/>' +
        '<rect x="74" y="16" width="10" height="6" fill="#ef4444"/>' +
        '<rect x="80" y="26" width="8" height="8" fill="#e5e7eb"/>' +
        '</svg>';

    const MISSINGNO_IMG_HTML =
        `<img class="rotom-missingno-sprite" src="${ROTOM_ANIM_ASSETS.missingno || ''}" alt="MissingNo." />`;

    function applyLiveEggEyes(kind) {
        const portal = document.getElementById('rotom-body-topbar-portal');
        const hosts = portal ? [portal] : Array.from(document.querySelectorAll('.rotom-chassis-top'));
        hosts.forEach((host) => {
            const idle = host.querySelector('.rotom-eyes-idle');
            if (!idle) return;
            if (!kind && !idle.dataset.preDittoHtml) return;
            if (idle.__dittoMorphT) { clearTimeout(idle.__dittoMorphT); idle.__dittoMorphT = null; }
            idle.classList.remove('ditto-morph-in');
            idle.classList.add('ditto-morph-out');
            idle.__dittoMorphT = setTimeout(() => {
                idle.__dittoMorphT = null;
                if (kind) {
                    if (!idle.dataset.preDittoHtml) idle.dataset.preDittoHtml = idle.innerHTML;
                    idle.innerHTML = kind === 'missingno' ? MISSINGNO_SVG_HTML : DITTO_SVG_HTML;
                } else if (idle.dataset.preDittoHtml) {
                    idle.innerHTML = idle.dataset.preDittoHtml;
                    delete idle.dataset.preDittoHtml;
                }
                idle.classList.remove('ditto-morph-out');
                void idle.offsetWidth;
                idle.classList.add('ditto-morph-in');
                setTimeout(() => idle.classList.remove('ditto-morph-in'), 400);
            }, 190);
        });
    }

    function spawnTempFx(cls, ms, innerHtml) {
        const el = document.createElement('div');
        el.className = cls;
        if (innerHtml) el.innerHTML = innerHtml;
        document.body.appendChild(el);
        setTimeout(() => el.remove(), ms);
    }

    function onInput(ev) {
        const t = ev.target;
        if (!t || t.tagName !== 'INPUT') return;
        const lbl = t.getAttribute('aria-label') || '';
        if (lbl === 'Suche' || lbl === 'Search') {
            const val = t.value || '';
            const low = val.toLowerCase();
            window.__rotomLiveSearch = val;
            window.dispatchEvent(new CustomEvent('rotom-live-search', { detail: val }));

            // Determine active search Easter Egg (ditto / missingno / splash)
            const egg = low.includes('ditto') ? 'ditto'
                : ((low.includes('missingno') || low.trim() === '0000') ? 'missingno' : '');
            const prevEgg = window.__rotomLiveEgg || '';
            if (egg !== prevEgg) {
                window.__rotomLiveEgg = egg;
                window.__rotomLiveDitto = (egg === 'ditto');
                applyLiveEggEyes(egg);
                if (egg === 'missingno') {
                    spawnTempFx('rotom-missingno-veil', 960, MISSINGNO_IMG_HTML);
                    if (window.__rotomShowNotes && typeof showRotomBubble === 'function') {
                        const mMsgs = [
                            'ERR0R #0000!! W-W-WAS?! Lösche bloß nicht deinen Spielstand — 128× Meisterball erkannt!',
                            'BZZZT-KRZZZT! Du bist am Ostufer der Zinnoberinsel vorbei gesurft, oder?!',
                            'WARNUNG: 6. Item im Beutel wurde auf 128 erhöht! (Spaß… mein Bildschirm flackert nur!)',
                            'Systemfehler! Vogel/Normal-Typ erkannt — das gehört definitiv nicht in Pokémon HOME!',
                        ];
                        setTimeout(() => { if (window.__rotomLiveEgg === 'missingno') showRotomBubble(mMsgs[Math.floor(Math.random() * mMsgs.length)], ''); }, 240);
                    }
                } else if (egg === 'ditto' && window.__rotomShowNotes && typeof showRotomBubble === 'function') {
                    const dMsgs = [
                        'Bzzzt… ja, hallo! Ich bin eindeutig… äh… Rotom! Total echt!',
                        'Blip-blop! Bin ein echter Elektro-Geist-Pokédex! Nicht pink. Gar nicht pink.',
                        'Äh… Bzzzt! Meine Schaltkreise sind 100 % echt und überhaupt nicht wabbelig!',
                        'Möchtest du einen Scan starten? *schleimige Geräusche* Ich meine: Bzzzt!',
                        'Ich habe schon immer hier gewohnt! Du hast mich nur… äh… komisch angeschaut!',
                        'Piep! Meine Blitzarme sind heute nur ein bisschen entspannt. Alles normal!',
                        'Vertrau mir, ich bin das Original-Rotom! *blinzelt leicht asynchron*',
                        'Bzzzt? Oh, das ist kein Ditto im Gehäuse. Definitiv ein sehr weiches Rotom!',
                        'Systemstatus: 100 % Rotom. 0 % Schleim. 0 % Wandler. Garantiert!',
                        'Mein Mund? Nein, der war schon immer nur eine dünne Linie. Liegt am Update!',
                        'Bzzzt… mein Elektro-Typ funktioniert super! *zuckt kurz rosa*',
                        'Pssst… sag bitte niemandem, dass das echte Rotom kurz Mittagspause macht.',
                    ];
                    const lastDm = window.__dittoLastTypeMsg || '';
                    const dmPool = dMsgs.filter((m) => m !== lastDm);
                    const dmPick = dmPool[Math.floor(Math.random() * dmPool.length)];
                    window.__dittoLastTypeMsg = dmPick;
                    setTimeout(() => {
                        if (window.__rotomLiveEgg === 'ditto') showRotomBubble(dmPick, '');
                    }, 240);
                }
            }
            const isSplash = low.includes('platscher') || low.includes('splash');
            if (isSplash && !window.__rotomSplashSaid) {
                window.__rotomSplashSaid = true;
                if (window.__rotomShowNotes && typeof showRotomBubble === 'function') {
                    showRotomBubble('Karpador setzt Platscher ein… aber nichts passiert!', '');
                }
            } else if (!isSplash) {
                window.__rotomSplashSaid = false;
            }
            const isArceus = low.includes('arceus');
            const portalArc = document.getElementById('rotom-body-topbar-portal');
            if (portalArc) portalArc.classList.toggle('rotom-arceus-aura', isArceus);
            if (isArceus && !window.__rotomArceusSaid) {
                window.__rotomArceusSaid = true;
                spawnTempFx(
                    'rotom-arceus-fx',
                    2200,
                    '<div class="rotom-arceus-ring"></div>' +
                    '<div class="rotom-arceus-ring r2"></div>' +
                    '<svg class="rotom-arceus-wheel" viewBox="0 0 200 200" fill="none">' +
                    '<circle cx="100" cy="100" r="68" stroke="#fde047" stroke-width="9"/>' +
                    '<circle cx="100" cy="100" r="54" stroke="#f59e0b" stroke-width="3" opacity="0.8"/>' +
                    '<rect x="94" y="8" width="12" height="32" rx="5" fill="#fde047"/>' +
                    '<rect x="94" y="160" width="12" height="32" rx="5" fill="#fde047"/>' +
                    '<rect x="8" y="94" width="32" height="12" rx="5" fill="#fde047"/>' +
                    '<rect x="160" y="94" width="32" height="12" rx="5" fill="#fde047"/>' +
                    '<circle cx="100" cy="28" r="7" fill="#10b981"/>' +
                    '<circle cx="100" cy="172" r="7" fill="#10b981"/>' +
                    '<circle cx="28" cy="100" r="7" fill="#10b981"/>' +
                    '<circle cx="172" cy="100" r="7" fill="#10b981"/>' +
                    '</svg>'
                );
                if (window.__rotomShowNotes && typeof showRotomBubble === 'function') {
                    const aMsgs = [
                        'Systeme stehen still… der Schöpfer betritt den Pokédex!',
                        'Bzzzt… *verbeugt sich digital* — Hallo, Chef! Alles läuft nach Plan!',
                        'Achtung: Göttliche Aura erkannt! Sogar meine Schaltkreise halten kurz den Atem an.',
                        'Die Speersäule vibriert! Urteilskraft auf 100 % geladen — heute glänzt bestimmt ein Shiny!',
                    ];
                    setTimeout(() => {
                        if ((window.__rotomLiveSearch || '').toLowerCase().includes('arceus')) {
                            showRotomBubble(aMsgs[Math.floor(Math.random() * aMsgs.length)], '');
                        }
                    }, 340);
                }
            } else if (!isArceus) {
                window.__rotomArceusSaid = false;
            }
            const isRotomSelf = low.includes('rotom') && !egg;
            if (isRotomSelf && !window.__rotomSelfSearchSaid) {
                window.__rotomSelfSearchSaid = true;
                const rSelfMsgs = [
                    'Öhm… suchst du etwa nach MIR?! Meine Kühlung läuft gleich rot an! Bzzzt!',
                    'H-hey, schau mich nicht so genau an — ich bin doch schon die ganze Zeit hier!',
                    'Wie schmeichelhaft! Ein Fan von meinem eigenen Eintrag? Bzzzt!',
                    'Achtung, Eigenwerbung: Laut meinen Daten bin ich 10/10 — danke fürs Suchen!',
                ];
                const lastRs = window.__rotomLastSelfSearchMsg || '';
                const rsPool = rSelfMsgs.filter((m) => m !== lastRs);
                const rSelfPick = rsPool[Math.floor(Math.random() * rsPool.length)];
                window.__rotomLastSelfSearchMsg = rSelfPick;
                setTimeout(() => {
                    if ((window.__rotomLiveSearch || '').toLowerCase().includes('rotom') && typeof window.__rotomPlaySpecialAnim === 'function') {
                        window.__rotomPlaySpecialAnim('shy_blush', rSelfPick, false);
                    }
                }, 220);
            } else if (!isRotomSelf) {
                window.__rotomSelfSearchSaid = false;
            }
        }
    }

    function blockSearchSubmit(ev) {
        const t = ev.target;
        if (!t || t.tagName !== 'INPUT') return;
        const lbl = t.getAttribute('aria-label') || '';
        if (lbl === 'Suche' || lbl === 'Search') {
            ev.stopPropagation();
            if (ev.stopImmediatePropagation) ev.stopImmediatePropagation();
        }
    }

    window.addEventListener('mousemove', onMove, { passive: true });
    document.addEventListener('click', onClick, false);
    document.addEventListener('input', onInput, true);
    ['change', 'blur', 'focusout'].forEach((evtName) => {
        document.addEventListener(evtName, blockSearchSubmit, true);
    });
    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('keyup', onKeyUp, true);
    window.addEventListener('blur', stopArrowScroll);
    window.addEventListener('rotom-dex-grid-updated', () => {
        dismissDexSyncVeil();
    });
}
"""

_tracker_component = st.components.v2.component(
    name="rotom_eye_tracker",
    html="",
    css=TRACKER_CSS,
    js=TRACKER_JS.replace("__ROTOM_RIG_ASSETS_JSON__", json.dumps(_load_rotom_anim_uris())),
)


def mount_rotom_eye_tracker(
    *,
    space_hunt_id: str = "",
    show_notes: bool = True,
    active_tab: str = "dex",
    idle_chats: dict[str, list[str]] | None = None,
    idle_min_ms: int = 150000,
    idle_max_ms: int = 240000,
    scroll_top_seq: int = 0,
    special_anim: dict[str, Any] | None = None,
    ditto_revert_ms: int = 0,
    quick_search_index: list[dict[str, Any]] | None = None,
    quick_search_bundle: dict[str, Any] | None = None,
    apple_touch_icon: str = "",
) -> dict[str, Any]:
    res = _tracker_component(
        key="rotom_eye_tracker_singleton",
        data={
            "spaceHuntId": space_hunt_id,
            "showNotes": show_notes,
            "activeTab": active_tab,
            "idleChats": idle_chats or {},
            "idleMinMs": int(idle_min_ms),
            "idleMaxMs": int(idle_max_ms),
            "scrollTopSeq": int(scroll_top_seq),
            "specialAnim": special_anim,
            "dittoRevertMs": int(ditto_revert_ms),
            "quickSearchIndex": quick_search_index or [],
            "quickSearchBundle": quick_search_bundle,
            "appleTouchIcon": apple_touch_icon,
        },
        on_poke_change=lambda: None,
        on_space_inc_change=lambda: None,
        on_ditto_end_change=lambda: None,
        on_cmdk_nav_change=lambda: None,
    )
    out: dict[str, Any] = {"poke": None, "space_inc": None, "ditto_end": None, "cmdk_nav": None}
    if res is not None:
        out["poke"] = res.get("poke") if hasattr(res, "get") else getattr(res, "poke", None)
        out["space_inc"] = res.get("space_inc") if hasattr(res, "get") else getattr(res, "space_inc", None)
        out["ditto_end"] = res.get("ditto_end") if hasattr(res, "get") else getattr(res, "ditto_end", None)
        out["cmdk_nav"] = res.get("cmdk_nav") if hasattr(res, "get") else getattr(res, "cmdk_nav", None)
    return out
