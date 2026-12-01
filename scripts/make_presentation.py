"""Build the 6-minute ECE 210 final presentation as a PowerPoint file.

Numbers come from verified result files in docs/results/ (read at build time)
or from verified step notes (literals, with their step cited). Output:
docs/presentation/H02_final_presentation.pptx

Order: base paper, problem, method, results (including the live board demo),
the conclusion on the base paper's method, then the energy and switching
metrics of our switching penalty.

Media in docs/presentation/media/: board-demo.mp4 (screen recording of
scripts/board_demo_view.py, converted from logic_video.mov) and its poster
frame. An optional board photo, icebreaker-board.jpg/.jpeg/.png, is embedded
when present; otherwise the slide shows a labelled frame to insert it into.

  .venv/bin/python scripts/make_presentation.py
"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.parts.image import Image
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT/'docs/results'
OUT = ROOT/'docs/presentation/H02_final_presentation.pptx'
MEDIA = ROOT/'docs/presentation/media'
VIDEO, POSTER = MEDIA/'board-demo.mp4', MEDIA/'board-demo-poster.png'
# Part of the recording that holds the demo text (the rest is empty terminal).
VIDEO_CROP = dict(left=0.01, right=0.66, top=0.035, bottom=0.73)


def board_photo():
    return next((p for p in (MEDIA/f'icebreaker-board.{e}' for e in ('jpg', 'jpeg', 'png')) if p.exists()), None)


def fit_picture(slide, path, x, y, w, h):
    """Add a picture scaled to fit inside the box, centred, keeping its aspect ratio."""
    iw, ih = Image.from_file(str(path)).size
    scale = min(w/iw, h/ih)
    pw, ph = iw*scale, ih*scale
    return slide.shapes.add_picture(str(path), Inches(x + (w - pw)/2), Inches(y + (h - ph)/2),
                                    Inches(pw), Inches(ph))

NAVY, TEAL, AMBER = RGBColor(0x14, 0x21, 0x3D), RGBColor(0x0E, 0x7C, 0x86), RGBColor(0xC2, 0x6A, 0x12)
INK, MUTED, CARD = RGBColor(0x1F, 0x29, 0x33), RGBColor(0x55, 0x60, 0x6B), RGBColor(0xEE, 0xF2, 0xF5)
WHITE, ICE, GREY = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xBF, 0xE3, 0xE6), RGBColor(0x8A, 0x93, 0x9B)
HEAD, BODY = 'Cambria', 'Calibri'
W, H = Inches(13.333), Inches(7.5)


def load(name):
    return json.loads((RES/name).read_text())


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=None):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {opts})."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get('font', font)
            f.size = Pt(o.get('size', size))
            f.bold = o.get('bold', bold)
            f.italic = o.get('italic', False)
            f.color.rgb = o.get('color', color)
    return box


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    s.shadow.inherit = False
    return s


def badge(slide, x, y, label, fill=TEAL, d=0.55, size=18):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name = Pt(size), True, BODY
    r.font.color.rgb = WHITE
    return c


def arrow(slide, x, y, w=0.35, h=0.3, color=GREY):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid()
    a.fill.fore_color.rgb = color
    a.line.fill.background()
    a.shadow.inherit = False


def background(slide, color):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = color


def title(slide, eyebrow, heading):
    text(slide, 0.6, 0.38, 12.1, 0.35, eyebrow.upper(), size=13, color=TEAL, bold=True)
    text(slide, 0.6, 0.7, 12.1, 0.8, heading, size=34, bold=True, font=HEAD, color=NAVY)


def footer(slide, note, n, dark=False):
    text(slide, 0.6, 6.8, 11.2, 0.5, note, size=10, color=ICE if dark else MUTED)
    text(slide, 12.0, 6.92, 0.75, 0.35, str(n), size=10, color=ICE if dark else MUTED, align=PP_ALIGN.RIGHT)


def style_chart(chart, size=12):
    chart.font.size = Pt(size)
    chart.font.name = BODY
    chart.font.color.rgb = MUTED


def build():
    ablation = load('step-4.9-penalty-ablation.json')['summary']
    pair = load('energy-pair-v1.json')
    power = load('radiant-power-estimate.json')
    probe = load('step-4.13-screening-probe.json')['metrics']
    seed1 = next(r for r in load('step-4.5-repeated-seeds.json')['rows'] if r['seed'] == 1)
    gray = load('step-4.11-gray-counters.json')['summary']
    board = load('step-6.5-board-demo.json')
    m1 = 100*(1 - probe['penalty']['M1']/probe['control']['M1'])
    logic_e = pair['comparison']['logic_dynamic_energy_saving_percent']
    u = power['reports']['uart_as_used']
    uart_uj = 1e6*power['uart_workload']['energy_per_prediction_j']
    stream_nj = 1e9*power['streaming']['energy_per_prediction_j']

    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]

    # 1 Title ---------------------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, NAVY)
    for r in range(5):
        for c in range(4):
            shade = [TEAL, RGBColor(0x1C, 0x5D, 0x6E), RGBColor(0x2A, 0x3A, 0x5C)][(r + 2*c) % 3]
            rect(s, 9.0 + c*0.95, 1.2 + r*0.95, 0.8, 0.8, shade)
    text(s, 0.7, 1.2, 8.0, 0.4, 'ECE 210 · PROJECT H02 · FINAL PRESENTATION', size=14, color=ICE, bold=True)
    text(s, 0.7, 1.75, 8.0, 1.6, 'Power-Aware Learned Logic', size=48, bold=True, font=HEAD, color=WHITE)
    text(s, 0.7, 3.45, 7.8, 1.0, 'Training differentiable logic gate networks to switch less on FPGAs',
         size=22, color=ICE)
    text(s, 0.7, 4.85, 8.0, 0.5, 'Anoop Deekshith Ravikumar  ·  Lakshmi Prasad Seetharamu', size=18, color=WHITE)
    text(s, 0.7, 5.35, 8.0, 0.4, 'UC Santa Cruz  ·  December 4, 2026', size=14, color=ICE)
    text(s, 0.7, 6.6, 8.0, 0.4, 'github.com/AnoopDeekshith/h02-difflogic-fpga', size=12, color=ICE)
    s.notes_slide.notes_text_frame.text = (
        'About 20 seconds. Our project builds on a neural network whose neurons are logic gates, so after '
        'training the model already is a digital circuit. We put it on an FPGA and asked whether we can train '
        'it to switch less, since switching costs energy.')

    # 2 What the paper is about ---------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'The base paper, and what we add', 'A neural network that is already a circuit')
    text(s, 0.6, 1.65, 12.1, 0.8,
         'A differentiable logic gate network learns which two-input logic gate each neuron should be. '
         'After training it is pure Boolean logic: no multiplications and no weight memory.', size=18, color=INK)
    cards = [('1', 'Build it', 'Train, discretize and export to Verilog; run it on an iCE40 FPGA and check it bit for bit.'),
             ('2', 'Train it to switch less', 'Add a penalty on how often gates toggle, since toggling is dynamic power.'),
             ('3', 'Measure what survives', 'Follow the saving to mapped LUTs and a vendor energy estimate; see where the routed board switches.')]
    for i, (n, head, body) in enumerate(cards):
        x = 0.6 + i*4.1
        rect(s, x, 2.85, 3.85, 3.3, CARD)
        badge(s, x + 0.3, 3.15, n)
        text(s, x + 0.3, 3.9, 3.3, 0.5, head, size=18, bold=True, font=HEAD, color=NAVY)
        text(s, x + 0.3, 4.45, 3.3, 1.6, body, size=15, color=INK)
    footer(s, 'Base paper: F. Petersen et al., "Deep Differentiable Logic Gate Networks," NeurIPS 2022', 2)
    s.notes_slide.notes_text_frame.text = (
        'About 40 seconds. Each neuron reads two bits and computes one of the 16 possible two-input logic '
        'functions. The paper makes that choice trainable. We did three things: build the full flow onto an '
        'FPGA and verify it exactly, train it to switch less, and measure how much of that survives on the chip.')

    # 3 The current problem --------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'The current problem', 'Edge inference is limited by energy')
    rect(s, 0.6, 1.75, 5.4, 4.6, NAVY)
    text(s, 0.95, 2.05, 4.8, 0.4, 'Dynamic power in CMOS', size=16, color=ICE, bold=True)
    text(s, 0.95, 2.6, 4.8, 1.0, 'P = Σ α · C · V² · f', size=30, bold=True, font=HEAD, color=WHITE)
    text(s, 0.95, 3.75, 4.8, 2.4,
         [[('α', {'bold': True, 'color': WHITE}), ('  how often a wire toggles per clock', {'color': ICE})],
          [('C', {'bold': True, 'color': WHITE}), ('  capacitance it charges', {'color': ICE})],
          [('V, f', {'bold': True, 'color': WHITE}), ('  supply voltage and clock', {'color': ICE})],
          [('A learned circuit can change α through training.', {'color': WHITE, 'italic': True})]],
         size=16, spacing=8)
    rows = [('Always-on devices run on tiny power budgets',
             'Wake words, wearables and sensors care about energy per decision as much as accuracy.'),
            ('Neural networks are costly in hardware',
             'Multiply-accumulate units and weight memory dominate their energy.'),
            ('Logic-gate nets remove MACs, not switching',
             'Prior hardware work on these networks optimizes accuracy or area, not toggling (to our knowledge).')]
    for i, (head, body) in enumerate(rows):
        y = 1.8 + i*1.55
        badge(s, 6.45, y + 0.05, str(i + 1), fill=AMBER, d=0.5, size=16)
        text(s, 7.15, y, 5.6, 0.45, head, size=17, bold=True, color=NAVY)
        text(s, 7.15, y + 0.45, 5.6, 0.9, body, size=14, color=MUTED)
    footer(s, 'Prior work: Wormald et al. 2026 (DLGNs on an Alveo FPGA, accuracy-only); Fieldhouse 2026 (area-aware DLGN training, ASIC); DiffPower 2026 (differentiable switching power, not DLGNs)', 3)
    s.notes_slide.notes_text_frame.text = (
        'About 35 seconds. Dynamic power is the sum over wires of how often each toggles, alpha, times its '
        'capacitance, voltage squared and clock. A logic-gate network removes multipliers and weight memory, so what remains is gates toggling, and the '
        'network itself is learned, so training could reduce alpha. Prior hardware work on these networks '
        'trained for accuracy or area only.')

    # 4 The base paper's solution -------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'The current solution, per the base paper', 'Learn the gates, then lock them')
    steps = [('Two input bits', 'a, b'), ('Soft neuron', 'mix of all 16 gates, softmax weights'),
             ('Train', 'gradient descent on the mix'), ('Discretize', 'keep the most likely gate')]
    for i, (head, body) in enumerate(steps):
        x = 0.6 + i*3.15
        rect(s, x, 1.85, 2.7, 1.55, CARD)
        text(s, x + 0.2, 1.98, 2.3, 0.45, head, size=17, bold=True, font=HEAD, color=NAVY)
        text(s, x + 0.2, 2.45, 2.3, 0.9, body, size=14, color=MUTED)
        if i < 3:
            arrow(s, x + 2.76, 2.47)
    text(s, 0.6, 3.75, 12.1, 0.5, 'After training: pure Boolean logic, a population count per class, and an argmax.',
         size=17, color=INK)
    stats = [('6 × 8,000', 'gates in the paper\'s small MNIST model'), ('97.69%', 'MNIST accuracy'),
             ('< 0.1 pt', 'accuracy lost by discretizing')]
    for i, (big, small) in enumerate(stats):
        x = 0.6 + i*4.1
        text(s, x, 4.55, 3.9, 0.9, big, size=40, bold=True, font=HEAD, color=TEAL)
        text(s, x, 5.45, 3.9, 0.7, small, size=15, color=MUTED)
    footer(s, 'Petersen et al., NeurIPS 2022: Table 1 (16 gates), Sec. 4 (relaxation), Table 4 (MNIST)', 4)
    s.notes_slide.notes_text_frame.text = (
        'About 30 seconds. The trick in the base paper: replace each gate by a probabilistic version and let '
        'each neuron be a softmax mixture of all 16, so it trains with ordinary gradient descent. Afterwards each neuron keeps its most likely gate, and inference '
        'is just logic, popcounts and an argmax. Their small MNIST model reaches 97.7 percent with almost no '
        'loss from discretizing.')

    # 5 How we did it ---------------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'How we did it', 'A verified flow from training to the board')
    flow = ['Train', 'Discretize', 'Export Verilog', 'Simulate bit-exact', 'Place & route', 'Run on iCEBreaker']
    for i, name in enumerate(flow):
        x = 0.6 + i*2.07
        rect(s, x, 1.75, 1.8, 1.05, NAVY)
        text(s, x + 0.1, 1.78, 1.6, 1.0, name, size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        if i < 5:
            arrow(s, x + 1.8, 2.13, w=0.27, h=0.28)
    text(s, 0.6, 2.95, 12.1, 0.45,
         'Digits 8×8 (192 input bits) · 4 layers × 1,000 gates · iCE40UP5K at 12 MHz · Yosys + nextpnr · NumPy golden model',
         size=13, color=MUTED)
    rect(s, 0.6, 3.6, 5.95, 2.95, CARD)
    text(s, 0.9, 3.8, 5.4, 0.45, 'Our addition: a DLGN switching penalty', size=18, bold=True, font=HEAD, color=NAVY)
    text(s, 0.9, 4.35, 5.4, 0.6, 'L = L_CE + λ · mean 2p(1 − p)', size=22, bold=True, color=TEAL)
    text(s, 0.9, 5.05, 5.4, 1.4,
         'p = how often a gate outputs 1 across a batch. 2p(1 − p) is the classic zero-delay toggle estimate '
         'for independent inputs (checked: within 1% of measured).', size=14, color=INK)
    rect(s, 6.75, 3.6, 5.95, 2.95, CARD)
    text(s, 7.05, 3.8, 5.4, 0.45, 'Measured at every stage', size=19, bold=True, font=HEAD, color=NAVY)
    chain = ['Software gates (NumPy)', 'Mapped LUTs (zero-delay simulation)', 'Routed board with real delays (glitches)',
             'Vendor power estimate (Lattice Radiant)']
    text(s, 7.05, 4.35, 5.4, 2.1, [[(f'{i + 1}.  ', {'bold': True, 'color': TEAL}), (c, {})] for i, c in enumerate(chain)],
         size=15, spacing=6)
    footer(s, 'Settings chosen on validation data only · plans frozen before each experiment · every step independently re-checked', 5)
    s.notes_slide.notes_text_frame.text = (
        'About 45 seconds. Every stage is scripted. No hardware number counts until the Verilog matches the '
        'NumPy golden model bit for bit, every class score and the predicted class. Our addition is one loss '
        'term: two p times one minus p, with p the batch-average output of each gate, which is the toggle '
        'probability if consecutive inputs are independent. We then measured switching at every stage, from '
        'software gates to the routed chip, and finally estimated energy with Lattice Radiant.')

    # 6 Results: the flow -----------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'Results', 'The network runs bit for bit on the real board')
    text(s, 0.6, 1.75, 5.2, 1.0, '450 / 450', size=54, bold=True, font=HEAD, color=TEAL)
    text(s, 0.6, 2.75, 5.2, 0.8, 'test images where every score and the class match Python, in simulation '
         'and on the iCEBreaker', size=15, color=MUTED)
    text(s, 0.6, 3.85, 5.2, 1.0, '0.22 pt', size=54, bold=True, font=HEAD, color=TEAL)
    text(s, 0.6, 4.85, 5.2, 0.8, 'accuracy lost by discretizing: 93.78% soft → 93.56% hard', size=15, color=MUTED)
    rows = [('Board design (UART + network)', 'Value'), ('LUT4 / flip-flops / carry', '3,449 / 911 / 167'),
            ('Logic cells used', '4,160 of 5,280'), ('Estimated Fmax (12 MHz target)', '19.4 MHz'),
            ('Latency to result', '2 clocks (167 ns)'), ('Core throughput (calculated)', '12 M images/s'),
            ('On the board, host-limited', f"≈ {board['wall_images_per_second']:.1f} images/s"),
            ('Fully pipelined variant', 'does not fit (6,575 cells)')]
    tbl = s.shapes.add_table(len(rows), 2, Inches(6.3), Inches(1.8), Inches(6.4), Inches(4.4)).table
    tbl.columns[0].width, tbl.columns[1].width = Inches(3.9), Inches(2.5)
    for r, (a, b) in enumerate(rows):
        for c, val in enumerate((a, b)):
            cell = tbl.cell(r, c)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (CARD if r % 2 else WHITE)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(15)
                    run.font.name = BODY
                    run.font.bold = r == 0
                    run.font.color.rgb = WHITE if r == 0 else INK
    footer(s, 'Historical exploratory model (its test set was seen during development) · Fmax is a nextpnr estimate', 6)
    s.notes_slide.notes_text_frame.text = (
        'About 35 seconds. This is the instructor\'s baseline: soft, hard and hardware versions agree. '
        'Discretizing costs only 0.22 points. More importantly, the hardware is bit-exact, not just equally '
        'accurate: six images have tied top scores, and only an exact check catches a wrong tie rule. The '
        'design uses about 79 percent of the chip and meets 12 MHz with margin. The fully pipelined version '
        'does not fit.')

    # 7 Results: live on the board -------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'Results', 'Running live on the iCEBreaker')
    vx, vy, vw = 0.6, 1.75, 7.4
    c = VIDEO_CROP
    vh = vw*(1 - c['top'] - c['bottom'])*976/((1 - c['left'] - c['right'])*1920)
    rect(s, vx - 0.06, vy - 0.06, vw + 0.12, vh + 0.12, NAVY, shape=MSO_SHAPE.RECTANGLE)
    mv = s.shapes.add_movie(str(VIDEO), Inches(vx), Inches(vy), Inches(vw), Inches(vh),
                            poster_frame_image=str(POSTER), mime_type='video/mp4')
    mv.crop_left, mv.crop_right, mv.crop_top, mv.crop_bottom = c['left'], c['right'], c['top'], c['bottom']
    text(s, vx, vy + vh + 0.12, vw, 0.6,
         'Screen recording (click to play): each digit goes to the board over USB; its answer is checked '
         'against the Python model, all 10 scores bit for bit.', size=13, color=MUTED)
    stats = [(f"{board['exact_matches']} / {board['images']}", 'replies bit-exact on the board'),
             (str(board['tied_images']), 'tied-score images, lowest class wins'),
             (f"≈ {board['wall_images_per_second']:.0f}/s", 'images, limited by the USB serial link')]
    for i, (big, small) in enumerate(stats):
        x = vx + i*2.5
        text(s, x, 5.2, 2.4, 0.7, big, size=28, bold=True, font=HEAD, color=TEAL)
        text(s, x, 5.85, 2.3, 0.8, small, size=13, color=INK)
    px, py, pw, ph = 8.35, 1.69, 4.35, 4.55
    photo = board_photo()
    if photo:
        fit_picture(s, photo, px, py, pw, ph)
    else:
        frame = rect(s, px, py, pw, ph, CARD, line=GREY)
        frame.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        text(s, px + 0.3, py + 1.6, pw - 0.6, 1.4,
             [[('iCEBreaker board photo', {'bold': True, 'color': NAVY, 'size': 16})],
              'Insert → Picture here, or save it as docs/presentation/media/icebreaker-board.jpg and rebuild'],
             size=12, color=MUTED, align=PP_ALIGN.CENTER)
    text(s, px, py + ph + 0.1, pw, 0.4, 'iCEBreaker V1.1b · Lattice iCE40UP5K · 12 MHz', size=13,
         color=MUTED, align=PP_ALIGN.CENTER)
    footer(s, 'Historical exploratory model · 115200-baud USB serial · '
              f"{board['board_accuracy_vs_labels']:.2%} of board answers match the true labels", 7)
    s.notes_slide.notes_text_frame.text = (
        'About 30 seconds. Here it is running on the real board. The laptop sends each digit over USB, the '
        'board answers, and the script checks all ten scores against the Python model. All 450 replies '
        'matched exactly, including the six tied images. It handles about 60 images per second, limited by '
        'the serial link, not by the network.')

    # 8 Conclusion on the base paper's method ---------------------------------
    s = prs.slides.add_slide(blank)
    background(s, NAVY)
    text(s, 0.7, 0.55, 11.9, 0.4, 'CONCLUSION', size=14, bold=True, color=ICE)
    text(s, 0.7, 0.95, 11.9, 0.9, 'The base paper\'s method works on a real FPGA', size=32, bold=True,
         font=HEAD, color=WHITE)
    points = [('Learned gates discretize cleanly',
               '93.78% soft → 93.56% hard on 8×8 digits (4 × 1,000 gates): only 0.22 points lost.'),
              ('The trained network is a circuit',
               'Verilog of logic gates, a popcount per class and an argmax: no multipliers, no weight memory.'),
              ('Exact on hardware',
               'Soft, hard, RTL and the iCEBreaker agree bit for bit on all 450 images, ties included.'),
              ('Fits a small FPGA',
               '4,160 of 5,280 logic cells; est. 19.4 MHz vs a 12 MHz target; answer 2 clocks after input.')]
    for i, (head, body) in enumerate(points):
        y = 1.95 + i*0.98
        badge(s, 0.7, y + 0.05, str(i + 1), fill=TEAL, d=0.5, size=16)
        text(s, 1.4, y, 11.2, 0.42, head, size=18, bold=True, color=WHITE)
        text(s, 1.4, y + 0.42, 11.2, 0.5, body, size=15, color=ICE)
    rect(s, 0.7, 5.95, 11.95, 0.65, RGBColor(0x22, 0x33, 0x55))
    text(s, 0.95, 6.0, 11.5, 0.55, [[('Next, our addition: ', {'bold': True, 'color': WHITE}),
                                     ('can training make this circuit switch less, and does that save energy?',
                                      {'color': ICE})]], size=15, anchor=MSO_ANCHOR.MIDDLE)
    footer(s, 'Historical exploratory model (its test set was seen during development) · Fmax is a nextpnr estimate', 8,
           dark=True)
    s.notes_slide.notes_text_frame.text = (
        'About 30 seconds. So, the conclusion for the base paper\'s method. It works: discretizing costs about '
        'a fifth of a point, the trained network is plain logic, and it runs exactly on a small FPGA, every '
        'score bit for bit. That completes the instructor\'s baseline. Now our addition: can we train this '
        'circuit to switch less, and does that save energy?')

    # 9 Switching ---------------------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'Energy and switching: what training saves', 'A 16% saving in software shrinks on the chip')
    cd = CategoryChartData()
    cd.categories = ['Software gates\n(NumPy)', 'Mapped core toggles\n(zero-delay sim)', 'Est. logic energy\n(Radiant)']
    cd.add_series('Reduction, λ = 0.3, seed 1 (%)', (round(seed1['relative_switching_reduction_percent'], 1),
                                                    round(m1, 1), round(logic_e, 1)))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.7), Inches(7.0), Inches(4.9), cd)
    ch = gf.chart
    style_chart(ch, 13)
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = 'Reduction vs control, λ = 0.3, seed 1 (%)'
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = INK
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    plot.data_labels.number_format = '0.0"%"'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.font.size = Pt(16)
    plot.data_labels.font.bold = True
    plot.data_labels.font.color.rgb = INK
    plot.series[0].format.fill.solid()
    plot.series[0].format.fill.fore_color.rgb = TEAL
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xDD, 0xE2, 0xE6)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(12)
    ch.category_axis.tick_labels.font.size = Pt(12)
    cards = [(f"−{ablation['batch']['mean_switching_reduction_percent']:.1f}%",
              f"gate switching over 4 seeds, but only {ablation['batch']['seeds_within_one_point']} of 4 stay "
              'within 1 point of accuracy'),
             (f"−{ablation['sample']['mean_switching_reduction_percent']:.1f}%",
              'with a per-sample penalty instead, at the same λ = 0.3 (one λ tried)'),
             ('0.8%', 'of the routed board\'s switching is the network; UART counters ≈ 79%'),
             (f"+{100*gray['board_timed_clock_once']['relative_change']:.0f}%",
              'board switching with textbook Gray-coded counters')]
    for i, (big, small) in enumerate(cards):
        y = 1.75 + i*1.25
        text(s, 8.0, y, 1.85, 0.7, big, size=28, bold=True, font=HEAD, color=AMBER if i == 3 else TEAL)
        text(s, 9.85, y + 0.05, 2.85, 1.15, small, size=14, color=INK)
    footer(s, 'Validation only (270 images) · chart: one predeclared seed, λ = 0.3 fails the 1-point rule; the 2.5% comes mostly from fewer LUTs/routing · 0.8% and 79%: historical model, 8 requests, one routed timed placement', 9)
    s.notes_slide.notes_text_frame.text = (
        'About 50 seconds, the key slide. Training with the penalty cuts gate switching about 17 percent on all '
        'four seeds, but only one seed stays within our one-point accuracy budget, so it is a trade-off. The '
        'per-sample version of the penalty, our ablation, cuts only 7 percent at the same lambda; we tried only one '
        'lambda for it. Then the chain: 16 percent fewer gate changes in software becomes about 3 percent '
        'once synthesis packs the gates into LUTs, and about 2.5 percent of estimated logic energy. On the '
        'routed board the network is under 1 percent of all switching; the serial interface dominates. A '
        'textbook fix there, Gray-coded counters, made the board switch 53 percent more.')

    # 10 Energy -------------------------------------------------------------
    s = prs.slides.add_slide(blank)
    background(s, WHITE)
    title(s, 'Energy and switching: what the chip spends', 'Energy depends on how the chip is used')
    cd = CategoryChartData()
    parts = [('Clock tree', u['clocks_dynamic_w']), ('Static', u['static_w']), ('I/O pins', u['io_dynamic_w']),
             ('All logic', u['logic_dynamic_w'])]
    cd.categories = [p[0] for p in parts]
    cd.add_series('UART board power', [round(100*p[1]/u['total_w'], 1) for p in parts])
    gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(0.6), Inches(1.75), Inches(4.6), Inches(4.6), cd)
    ch = gf.chart
    style_chart(ch, 12)
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(12)
    plot = ch.plots[0]
    plot.has_data_labels = True
    plot.data_labels.number_format = '0"%"'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(13)
    plot.data_labels.font.bold = True
    plot.data_labels.font.color.rgb = WHITE
    for pt, color in zip(plot.series[0].points, (NAVY, GREY, RGBColor(0x5B, 0x8F, 0xA8), AMBER)):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = color
    cards = [('Over the serial link (as used)', f'≈ {uart_uj:.0f} µJ', 'per prediction: '
              f"{1e3*u['total_w']:.1f} mW for 3.4 ms. Mostly clock tree; all logic only "
              f"{100*u['logic_dynamic_w']/u['total_w']:.0f}%, so a penalty cannot move it much."),
             ('Streaming one image per clock', f'≈ {stream_nj:.1f} nJ', 'per inference (calculated). Logic is '
              f"{100*power['reports']['streaming_logic_42']['logic_dynamic_w']/power['reports']['streaming_logic_42']['total_w']:.0f}%; "
              f'λ = 0.3 cuts logic energy ≈ {logic_e:.1f}% (seed 1, one placement, −1.1 pt accuracy); total saving not established.')]
    for i, (head, big, body) in enumerate(cards):
        y = 1.75 + i*2.4
        rect(s, 5.6, y, 7.1, 2.2, CARD)
        text(s, 5.9, y + 0.15, 6.5, 0.4, head, size=16, bold=True, color=NAVY)
        text(s, 5.9, y + 0.55, 2.4, 0.8, big, size=32, bold=True, font=HEAD, color=TEAL)
        text(s, 8.35, y + 0.6, 4.2, 1.5, body, size=14, color=INK)
    footer(s, 'Lattice Radiant 2026.1.1 estimate, "Preliminary", 12 MHz, one placement, simulated activity, not measured · 16 µJ / 5.4 nJ: historical-model build; 2.5%: seed-1 pair builds', 10)
    s.notes_slide.notes_text_frame.text = (
        'About 45 seconds. For static versus dynamic power and energy per inference we used Lattice Radiant, '
        'the iCE40\'s own power tool, with our simulated activity; it takes one activity factor per clock '
        'domain. Over the serial link the chip mostly '
        'waits: about 4.7 milliwatts, about 16 microjoules per prediction, dominated by the clock tree, with all '
        'logic at 7 percent. Streaming one image per clock, logic dominates, about 5.4 nanojoules per inference, '
        'and there the penalty saves about 2.5 percent of logic energy, mostly because the penalized design has about '
        '2 percent fewer LUTs and routing elements; lower per-net activity is only about 0.9 points of it. This is a vendor estimate, not a measurement. Thank you.')

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f'wrote {OUT} ({len(prs.slides)} slides)')


if __name__ == '__main__':
    build()
