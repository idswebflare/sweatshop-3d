import cairocffi as cairo, math, os
os.makedirs('pwa/icons', exist_ok=True)
def icon(S, path, maskable=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s); c.scale(S / 512, S / 512)
    # background
    g = cairo.RadialGradient(256, 180, 20, 256, 256, 380); g.add_color_stop_rgb(0, .13, .2, .34); g.add_color_stop_rgb(1, .02, .03, .05)
    if not maskable:
        r = 96; c.new_sub_path(); c.arc(512 - r, r, r, -math.pi / 2, 0); c.arc(512 - r, 512 - r, r, 0, math.pi / 2); c.arc(r, 512 - r, r, math.pi / 2, math.pi); c.arc(r, r, r, math.pi, 3 * math.pi / 2); c.close_path(); c.set_source(g); c.fill()
    else:
        c.rectangle(0, 0, 512, 512); c.set_source(g); c.fill()
    k = .78 if maskable else 1.0
    c.translate(256, 256); c.scale(k, k); c.translate(-256, -256)
    # tower
    c.set_source_rgb(.09, .12, .18); c.rectangle(170, 120, 150, 290); c.fill()
    c.set_source_rgb(.12, .16, .24); c.rectangle(320, 170, 40, 240); c.fill()
    for row in range(9):
        for col in range(4):
            lit = (row * 3 + col * 5) % 7 < 4
            c.set_source_rgb(*((1, .82, .45) if lit else (.25, .32, .45))); c.rectangle(184 + col * 34, 138 + row * 30, 22, 16); c.fill()
    c.set_source_rgb(.96, .76, .26); c.rectangle(150, 405, 230, 12); c.fill()
    # bat
    c.save(); c.translate(300, 330); c.rotate(-0.75)
    c.move_to(-12, 80); c.line_to(-20, -60); c.curve_to(-26, -120, -20, -150, 0, -158); c.curve_to(20, -150, 26, -120, 20, -60); c.line_to(12, 80); c.close_path()
    lg = cairo.LinearGradient(-26, 0, 26, 0); lg.add_color_stop_rgb(0, .55, .3, .14); lg.add_color_stop_rgb(.5, .82, .52, .27); lg.add_color_stop_rgb(1, .5, .27, .12)
    c.set_source(lg); c.fill()
    c.set_source_rgb(.15, .1, .07); c.rectangle(-14, 80, 28, 26); c.fill()
    c.restore()
    s.write_to_png(path)
icon(192, 'pwa/icons/icon-192.png'); icon(512, 'pwa/icons/icon-512.png'); icon(512, 'pwa/icons/maskable-512.png', True); icon(180, 'pwa/icons/apple-180.png', True)
print('icons ok')
