#!/usr/bin/env python3
"""Gera um Reel/Story vertical (1080x1920) do MeuBotZap a partir de um spec JSON.

Uso: python3 reel.py spec.json narr.wav saida.mp4

spec = {
  "transitions": ["slideleft", ...],         # opcional, uma por corte
  "scenes": [
    {"type": "chat"|"logo"|"list"|"qr"|"cta"|"big",
     "start": s, "end": s,                    # tempos na narracao
     "title": "...", "subtitle": "...",
     "items": [...],                          # list: itens; chat: [["c"|"b", "texto"], ...]
     "badge": "..."}
  ]
}
"""
import json, math, random, subprocess, sys, os
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
T = 0.4  # duracao da transicao

BG1 = (0.035, 0.07, 0.09)
BG2 = (0.02, 0.16, 0.12)
GREEN = (0.145, 0.827, 0.4)
GREEN_D = (0.0, 0.55, 0.36)
WHITE = (1, 1, 1)
MUTED = (0.72, 0.8, 0.78)
CARD = (0.09, 0.15, 0.17)
BUBBLE_C = (0.14, 0.2, 0.23)
BUBBLE_B = (0.0, 0.37, 0.29)

DEFAULT_TRANS = ["slideleft", "circleopen", "wipeup", "smoothleft", "zoomin",
                 "slideup", "radial", "smoothup", "fadeblack"]


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def back(t):
    t = max(0.0, min(1.0, t))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def font(ctx, size, weight="bold"):
    fam = {"black": "Inter ExtraBold", "bold": "Inter", "semi": "Inter SemiBold",
           "med": "Inter Medium", "reg": "Inter"}[weight]
    w = cairo.FONT_WEIGHT_BOLD if weight in ("bold",) else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, w)
    ctx.set_font_size(size)


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def wrap(ctx, text, maxw):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        test = (cur + " " + wd).strip()
        if ctx.text_extents(test)[4] > maxw and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def text_block(ctx, text, y, size, weight, color, t, maxw=920, lh=1.12, align="center",
               highlight=None):
    """Desenha texto com quebra; cada linha entra subindo. Retorna y final."""
    font(ctx, size, weight)
    lines = wrap(ctx, text, maxw)
    for i, ln in enumerate(lines):
        p = ease((t - i * 0.08) / 0.45)
        ext = ctx.text_extents(ln)
        x = (W - ext[4]) / 2 if align == "center" else 80
        ctx.save()
        cx, cy = x, y + size + (1 - p) * 60
        sp = ctx.text_extents("a a")[4] - 2 * ctx.text_extents("a")[4]
        for wd in ln.split():
            hl = highlight and wd in highlight
            ctx.set_source_rgba(*(GREEN if hl else color), p)
            ctx.move_to(cx, cy)
            ctx.show_text(wd)
            cx += ctx.text_extents(wd)[4] + sp
        ctx.restore()
        y += size * lh
    return y


def background(ctx, gt):
    g = cairo.LinearGradient(0, 0, W * 0.4, H)
    g.add_color_stop_rgb(0, *BG1)
    g.add_color_stop_rgb(1, *BG2)
    ctx.set_source(g)
    ctx.paint()
    for i, (cx, cy, r, sp) in enumerate([(200, 400, 520, 0.25), (900, 1500, 620, 0.18),
                                         (850, 300, 380, 0.3)]):
        x = cx + math.sin(gt * sp + i) * 90
        y = cy + math.cos(gt * sp * 1.3 + i) * 110
        rg = cairo.RadialGradient(x, y, 0, x, y, r)
        rg.add_color_stop_rgba(0, *GREEN, 0.16 if i != 2 else 0.08)
        rg.add_color_stop_rgba(1, *GREEN, 0)
        ctx.set_source(rg)
        ctx.paint()
    # grade sutil
    ctx.set_source_rgba(1, 1, 1, 0.035)
    ctx.set_line_width(1)
    off = (gt * 20) % 90
    for x in range(0, W + 90, 90):
        ctx.move_to(x - off, 0); ctx.line_to(x - off, H)
    for y in range(0, H + 90, 90):
        ctx.move_to(0, y + off); ctx.line_to(W, y + off)
    ctx.stroke()


def chrome(ctx, gt, total):
    # marca d'agua e barra de progresso
    font(ctx, 34, "semi")
    s = "meubotzap.com"
    ext = ctx.text_extents(s)
    ctx.set_source_rgba(1, 1, 1, 0.55)
    ctx.move_to((W - ext[4]) / 2, H - 120)
    ctx.show_text(s)
    ctx.set_source_rgba(1, 1, 1, 0.12)
    rrect(ctx, 80, H - 80, W - 160, 8, 4); ctx.fill()
    ctx.set_source_rgb(*GREEN)
    rrect(ctx, 80, H - 80, max(8, (W - 160) * gt / total), 8, 4); ctx.fill()


def robot(ctx, cx, cy, s, t):
    """Logo simples: robo dentro de balao."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(s, s)
    # balao
    ctx.set_source_rgb(*GREEN)
    ctx.arc(0, 0, 150, 0, 2 * math.pi); ctx.fill()
    ctx.move_to(-120, 90); ctx.line_to(-160, 170); ctx.line_to(-50, 130); ctx.close_path(); ctx.fill()
    # cabeca
    ctx.set_source_rgb(*BG1)
    rrect(ctx, -85, -60, 170, 125, 38); ctx.fill()
    ctx.set_line_width(10); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, -60); ctx.line_to(0, -95); ctx.stroke()
    ctx.arc(0, -100, 14, 0, 2 * math.pi); ctx.fill()
    blink = 0.15 if (t % 2.2) > 2.05 else 1.0
    ctx.set_source_rgb(*GREEN)
    for ex in (-38, 38):
        ctx.save(); ctx.translate(ex, -5); ctx.scale(1, blink)
        ctx.arc(0, 0, 17, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.set_line_width(9)
    ctx.arc(0, 25, 26, 0.2 * math.pi, 0.8 * math.pi); ctx.stroke()
    ctx.restore()


def check(ctx, x, y, s, p, color=GREEN):
    ctx.save()
    ctx.set_source_rgba(*color, 1)
    ctx.arc(x, y, s, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*BG1); ctx.set_line_width(s * 0.22)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    pts = [(x - s * 0.45, y), (x - s * 0.1, y + s * 0.35), (x + s * 0.5, y - s * 0.35)]
    ctx.move_to(*pts[0])
    if p < 0.5:
        q = p / 0.5
        ctx.line_to(pts[0][0] + (pts[1][0] - pts[0][0]) * q, pts[0][1] + (pts[1][1] - pts[0][1]) * q)
    else:
        q = (p - 0.5) / 0.5
        ctx.line_to(*pts[1])
        ctx.line_to(pts[1][0] + (pts[2][0] - pts[1][0]) * q, pts[1][1] + (pts[2][1] - pts[1][1]) * q)
    ctx.stroke()
    ctx.restore()


def badge(ctx, text, y, t):
    p = back(t / 0.5)
    font(ctx, 40, "bold")
    ext = ctx.text_extents(text)
    bw, bh = ext[4] + 80, 84
    ctx.save()
    ctx.translate(W / 2, y + bh / 2)
    ctx.scale(max(0.01, p), max(0.01, p))
    ctx.set_source_rgba(*GREEN, 0.16)
    rrect(ctx, -bw / 2, -bh / 2, bw, bh, bh / 2); ctx.fill()
    ctx.set_source_rgb(*GREEN); ctx.set_line_width(3)
    rrect(ctx, -bw / 2, -bh / 2, bw, bh, bh / 2); ctx.stroke()
    ctx.move_to(-ext[4] / 2, 14); ctx.show_text(text)
    ctx.restore()


# ---------- cenas ----------

def scene_chat(ctx, sc, t):
    y = 230
    if sc.get("badge"):
        badge(ctx, sc["badge"], y, t); y += 140
    y = text_block(ctx, sc["title"], y, 92, "black", WHITE, t, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        y = text_block(ctx, sc["subtitle"], y + 20, 46, "med", MUTED, t - 0.15)
    # celular
    py = max(y + 60, 860)
    pw, ph = 700, 1700 - py - 60
    px = (W - pw) / 2
    p = ease((t - 0.2) / 0.5)
    ctx.save(); ctx.translate(0, (1 - p) * 300)
    ctx.set_source_rgba(*CARD, 0.95 * p); rrect(ctx, px, py, pw, ph, 50); ctx.fill()
    ctx.set_source_rgba(*GREEN_D, p); rrect(ctx, px, py, pw, 110, 50); ctx.fill()
    ctx.rectangle(px, py + 60, pw, 50); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, p)
    ctx.arc(px + 70, py + 55, 30, 0, 2 * math.pi); ctx.fill()
    font(ctx, 36, "bold"); ctx.move_to(px + 120, py + 50); ctx.show_text(sc.get("chat_name", "Cliente"))
    font(ctx, 26, "reg"); ctx.set_source_rgba(1, 1, 1, 0.75 * p)
    ctx.move_to(px + 120, py + 85); ctx.show_text(sc.get("chat_status", "online"))
    by = py + 150
    for i, (who, msg) in enumerate(sc.get("items", [])):
        q = back((t - 0.5 - i * 0.55) / 0.4)
        if q <= 0:
            break
        font(ctx, 34, "med")
        lines = wrap(ctx, msg, pw - 220)
        bh = 40 + 44 * len(lines)
        bw = max(ctx.text_extents(l)[4] for l in lines) + 60
        bx = px + 30 if who == "c" else px + pw - 30 - bw
        ctx.save()
        ox = bx if who == "c" else bx + bw
        ctx.translate(ox, by); ctx.scale(q, q); ctx.translate(-ox, -by)
        ctx.set_source_rgb(*(BUBBLE_C if who == "c" else BUBBLE_B))
        rrect(ctx, bx, by, bw, bh, 26); ctx.fill()
        ctx.set_source_rgb(*WHITE)
        for j, l in enumerate(lines):
            ctx.move_to(bx + 30, by + 58 + j * 44); ctx.show_text(l)
        ctx.restore()
        by += bh + 24
        if by > py + ph - 120:
            break
    ctx.restore()


def scene_logo(ctx, sc, t):
    s = back(t / 0.6)
    robot(ctx, W / 2, 760, max(0.01, s) * 1.6, t)
    y = text_block(ctx, sc["title"], 1110, 120, "black", WHITE, t - 0.25, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        text_block(ctx, sc["subtitle"], y + 30, 54, "med", MUTED, t - 0.4)


def scene_list(ctx, sc, t):
    y = 260
    if sc.get("badge"):
        badge(ctx, sc["badge"], y, t); y += 140
    y = text_block(ctx, sc["title"], y, 96, "black", WHITE, t, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        y = text_block(ctx, sc["subtitle"], y + 20, 46, "med", MUTED, t - 0.15)
    y = max(y + 80, 900)
    items = sc.get("items", [])
    step = min(170, (1650 - y) / max(1, len(items)))
    for i, it in enumerate(items):
        p = ease((t - 0.45 - i * 0.35) / 0.4)
        if p <= 0:
            continue
        ctx.save(); ctx.translate((1 - p) * 500, 0)
        ctx.set_source_rgba(*CARD, 0.92 * p)
        rrect(ctx, 90, y, W - 180, step - 30, 32); ctx.fill()
        check(ctx, 170, y + (step - 30) / 2, 38, ease((t - 0.7 - i * 0.35) / 0.35))
        font(ctx, 44, "semi"); ctx.set_source_rgba(*WHITE, p)
        ctx.move_to(240, y + (step - 30) / 2 + 16); ctx.show_text(it)
        ctx.restore()
        y += step


def qr_matrix(n=25, seed=7):
    rnd = random.Random(seed)
    m = [[rnd.random() < 0.48 for _ in range(n)] for _ in range(n)]
    for (ox, oy) in ((0, 0), (n - 7, 0), (0, n - 7)):
        for i in range(-1, 8):
            for j in range(-1, 8):
                x, y = ox + i, oy + j
                if 0 <= x < n and 0 <= y < n:
                    m[y][x] = (0 <= i <= 6 and 0 <= j <= 6) and (
                        i in (0, 6) or j in (0, 6) or (2 <= i <= 4 and 2 <= j <= 4))
    return m


QR = qr_matrix()


def scene_qr(ctx, sc, t):
    y = 230
    if sc.get("badge"):
        badge(ctx, sc["badge"], y, t); y += 140
    y = text_block(ctx, sc["title"], y, 96, "black", WHITE, t, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        y = text_block(ctx, sc["subtitle"], y + 20, 48, "med", MUTED, t - 0.15)
    size = 620
    qx, qy = (W - size) / 2, max(y + 90, 900)
    p = back((t - 0.3) / 0.5)
    ctx.save()
    ctx.translate(W / 2, qy + size / 2); ctx.scale(max(0.01, p), max(0.01, p))
    ctx.translate(-W / 2, -(qy + size / 2))
    ctx.set_source_rgb(1, 1, 1); rrect(ctx, qx - 40, qy - 40, size + 80, size + 80, 40); ctx.fill()
    n = len(QR); c = size / n
    ctx.set_source_rgb(*BG1)
    for j in range(n):
        for i in range(n):
            if QR[j][i]:
                ctx.rectangle(qx + i * c, qy + j * c, c + 0.5, c + 0.5)
    ctx.fill()
    ctx.restore()
    # linha de leitura
    if t > 0.8:
        sy = qy + (math.sin((t - 0.8) * 3) * 0.5 + 0.5) * size
        g = cairo.LinearGradient(0, sy - 40, 0, sy + 4)
        g.add_color_stop_rgba(0, *GREEN, 0); g.add_color_stop_rgba(1, *GREEN, 0.55)
        ctx.set_source(g); ctx.rectangle(qx - 40, sy - 40, size + 80, 44); ctx.fill()
        ctx.set_source_rgb(*GREEN); ctx.rectangle(qx - 40, sy, size + 80, 6); ctx.fill()
    # cantoneiras
    ctx.set_source_rgb(*GREEN); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    m, L = 80, 90
    for (x, y0, dx, dy) in ((qx - m, qy - m, 1, 1), (qx + size + m, qy - m, -1, 1),
                            (qx - m, qy + size + m, 1, -1), (qx + size + m, qy + size + m, -1, -1)):
        ctx.move_to(x, y0 + dy * L); ctx.line_to(x, y0); ctx.line_to(x + dx * L, y0)
    ctx.stroke()


def scene_big(ctx, sc, t):
    y = 520
    if sc.get("badge"):
        badge(ctx, sc["badge"], y - 160, t)
    big = sc.get("big", "")
    if big:
        p = back(t / 0.55)
        font(ctx, 300, "black")
        ext = ctx.text_extents(big)
        ctx.save(); ctx.translate(W / 2, y + 200); ctx.scale(max(0.01, p), max(0.01, p))
        ctx.set_source_rgb(*GREEN); ctx.move_to(-ext[4] / 2, 100); ctx.show_text(big)
        ctx.restore()
        y += 420
    y = text_block(ctx, sc["title"], y, 92, "black", WHITE, t - 0.2, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        y = text_block(ctx, sc["subtitle"], y + 30, 50, "med", MUTED, t - 0.35)
    for i, it in enumerate(sc.get("items", [])):
        p = ease((t - 0.6 - i * 0.3) / 0.4)
        if p <= 0: continue
        font(ctx, 46, "semi")
        ext = ctx.text_extents(it)
        x = (W - ext[4] - 70) / 2
        check(ctx, x + 22, y + 70, 26, ease((t - 0.8 - i * 0.3) / 0.3))
        ctx.set_source_rgba(*WHITE, p); ctx.move_to(x + 70, y + 86); ctx.show_text(it)
        y += 90


def scene_cta(ctx, sc, t):
    robot(ctx, W / 2, 470, 0.9 * max(0.01, back(t / 0.5)), t)
    y = text_block(ctx, sc["title"], 720, 104, "black", WHITE, t - 0.15, highlight=sc.get("hl"))
    if sc.get("subtitle"):
        y = text_block(ctx, sc["subtitle"], y + 20, 54, "med", MUTED, t - 0.3)
    # botao
    p = back((t - 0.5) / 0.5)
    pulse = 1 + 0.03 * math.sin(t * 6) if t > 1 else 1
    by = max(y + 100, 1250)
    label = sc.get("button", "meubotzap.com")
    font(ctx, 64, "black")
    ext = ctx.text_extents(label)
    bw, bh = ext[4] + 140, 150
    ctx.save(); ctx.translate(W / 2, by + bh / 2); s = max(0.01, p) * pulse; ctx.scale(s, s)
    ctx.set_source_rgba(*GREEN, 0.25); rrect(ctx, -bw / 2 - 14, -bh / 2 - 14, bw + 28, bh + 28, (bh + 28) / 2); ctx.fill()
    ctx.set_source_rgb(*GREEN); rrect(ctx, -bw / 2, -bh / 2, bw, bh, bh / 2); ctx.fill()
    ctx.set_source_rgb(*BG1); ctx.move_to(-ext[4] / 2, 23); ctx.show_text(label)
    ctx.restore()
    for i, it in enumerate(sc.get("items", [])):
        q = ease((t - 0.9 - i * 0.25) / 0.4)
        if q <= 0: continue
        font(ctx, 44, "semi"); ext = ctx.text_extents(it)
        ctx.set_source_rgba(*MUTED, q)
        ctx.move_to((W - ext[4]) / 2, by + bh + 110 + i * 70); ctx.show_text(it)


SCENES = {"chat": scene_chat, "logo": scene_logo, "list": scene_list, "qr": scene_qr,
          "big": scene_big, "cta": scene_cta}


def render(spec, narr, out, stills=None):
    scenes = spec["scenes"]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", narr]).strip())
    total = min(max(dur + 0.8, scenes[-1]["end"]), 59.5)
    scenes[-1]["end"] = total
    trans = spec.get("transitions") or DEFAULT_TRANS
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)

    def draw(i, gt):
        sc = scenes[i]
        background(ctx, gt)
        SCENES[sc["type"]](ctx, sc, gt - sc["start"])
        chrome(ctx, gt, total)

    if stills:
        for (i, gt) in stills:
            draw(i, gt)
            surf.write_to_png(f"still_{i}_{gt:.1f}.png")
        return

    os.makedirs("clips", exist_ok=True)
    clips = []
    n = len(scenes)
    for i, sc in enumerate(scenes):
        a = 0 if i == 0 else sc["start"] - T / 2
        b = total if i == n - 1 else sc["end"] + T / 2
        nf = round((b - a) * FPS)
        path = f"clips/c{i}.mp4"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                              "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path],
                             stdin=subprocess.PIPE)
        for f in range(nf):
            gt = a + f / FPS
            draw(i, max(gt, sc["start"] - 0.0) if False else gt)
            surf.flush()
            p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait()
        clips.append((path, a, b))

    # encadeia xfade
    args = ["ffmpeg", "-v", "error", "-y"]
    for c in clips:
        args += ["-i", c[0]]
    args += ["-i", narr]
    fc, last = [], "[0:v]"
    for i in range(1, n):
        off = scenes[i - 1]["end"] - T / 2
        tr = trans[(i - 1) % len(trans)]
        lbl = f"[v{i}]"
        fc.append(f"{last}[{i}:v]xfade=transition={tr}:duration={T}:offset={off:.3f}{lbl}")
        last = lbl
    fc.append(f"[{n}:a]apad,atrim=0:{total:.3f},afade=t=out:st={total-0.4:.3f}:d=0.4[a]")
    args += ["-filter_complex", ";".join(fc), "-map", last, "-map", "[a]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
             "-movflags", "+faststart", "-t", f"{total:.3f}", out]
    subprocess.run(args, check=True)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    stills = None
    if len(sys.argv) > 4 and sys.argv[4] == "--stills":
        stills = [(i, (s["start"] + s["end"]) / 2 + 0.6) for i, s in enumerate(spec["scenes"])]
    render(spec, sys.argv[2], sys.argv[3], stills)
