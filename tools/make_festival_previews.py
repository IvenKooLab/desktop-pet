"""Render the original 4x4 festival performance sheets as transparent GIFs."""
from PIL import Image
from make_christmas_previews import ROOT, save_transparent

# Zero-based pose IDs and exposure in milliseconds. Exclude lion pose 4
# (duplicate face). Reuse the crouch between the two side-to-side flourishes.
CLIPS = {
    'spring-festival': (
        [298,296,295,295],
        [(0,240),(1,140),(2,130),(3,140),(6,110),(7,220),
         (8,150),(9,120),(10,120),(6,90),(11,190),(7,130),(8,170),
         (9,140),(10,130),(6,90),(11,180),(7,140),(6,120),
         (12,140),(13,280),(12,90),(5,100),(6,90),(3,100),(14,170),(15,140)]),
    'dragon-boat': (
        [303,302,303,303],
        [(0,240),(1,130),(2,170),(1,70),(3,190),(4,140),(5,120),
         (6,170),(5,70),(4,60),(7,150),(8,160),(9,120),(8,90),(10,120),
         (8,90),(11,110),(8,80),(10,100),(8,80),(9,100),(8,100),
         (15,120),(12,230),(15,80),(13,150),(14,260),(12,80),(15,160)]),
    'mid-autumn': (
        [293,292,293,294],
        [(0,260),(1,160),(2,150),(3,180),(4,150),(5,240),(6,200),
         (7,160),(8,150),(9,160),(10,170),(11,130),(12,150),
         (11,130),(12,170),(13,190),(14,320),(13,140),(12,110),(10,100),(8,110),(7,130),(15,220)]),
}


# Pose timings are centiseconds. The frame order follows the physical beat of
# each performance; in particular, don't interpolate across contacts or blinks.
def beats(times, order=range(16)):
    assert len(times) == len(order)
    return [(pose, delay * 10) for pose, delay in zip(order, times)]


# Baseline per row, measured inside each cell. Keep the same camera scale even
# when the figure bends, drops a prop or raises its hands.
EXTRA = {
    'spring-envelope': ([290,290,291,291], beats(
        [28,14,17,23,14,12,12,15,20,31,18,13,27,13,18,24])),
    'spring-dumpling': ([299,298,299,300], beats(
        [21,14,13,17,12,13,15,14,13,16,18,23,20,26,11,13,18,24,18,18],
        [0,1,2,3,2,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15])),
    'moon-lantern': ([292,292,292,293], beats(
        [28,18,16,15,15,18,20,24,36,22,17,15,14,16,18,25])),
    'spring-scroll': ([294,295,294,295], beats(
        [20,16,13,12,15,26,15,30,17,30,22,16,14,12,16,21])),
    'boat-paddle': ([290,290,290,290], beats(
        [17,16,14,12,11,10,10,11,12,13,14,16,17,18,19,18])),
    'boat-zongzi': ([298,295,292,291], beats(
        [24,18,14,19,22,20,14,18,21,17,22,15,14,18,21,27,14,11],
        [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,14,13])),
    'spring-sparkler': ([294,295,294,295], beats(
        [26,20,15,18,16,14,18,21,18,14,13,17,20,24,19,22])),
    'spring-gong': ([300,300,300,301], beats(
        [24,15,13,21,10,9,12,16,22,15,14,19,10,9,16,27])),
    'boat-egg': ([302,299,296,294], beats(
        [21,17,15,14,18,19,22,24,18,20,24,31,21,17,17,22])),
    'boat-pouch': ([304,299,302,295], beats(
        [26,18,16,15,17,24,23,15,9,11,16,19,22,18,16,22])),
    'boat-thread': ([296,296,295,296], beats(
        [22,18,18,17,15,16,19,22,16,18,20,25,30,17,15,18])),
    'moon-telescope': ([293,286,277,274], beats(
        [23,17,15,17,23,23,28,17,15,16,23,27,22,18,16,19])),
    'moon-bake': ([303,303,303,304], beats(
        [21,17,15,14,17,18,22,15,18,20,24,25,24,19,19,13,21],
        [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,1,15])),
    'moon-pestle': ([306,305,306,306], beats(
        [21,16,15,13,12,15,19,24,25,19,13,11,16,22,27,24])),
    'moon-cloud': ([295,294,291,294], beats(
        [26,23,24,32,24,21,19,21,26,35,28,24,22,20,22,24])),
}

# Desk edge, sitting position or tripod location relative to the grid.
OFFSETS = {
    'boat-pouch': (24, 11, -1, -14),
    'boat-egg': (8, 3, -2, -7),
    'boat-zongzi': (12, 5, 0, -6),
    'moon-telescope': (14, 6, 0, -8),
}


def render(name, ground, timeline):
    sheet = Image.open(ROOT / 'assets/festivals' / (name+'.png')).convert('RGBA')
    assert sheet.size == ((1261, 1247) if name == "boat-pouch" else (1254, 1254))
    pitch = 313.5
    rows = (0, 310, 616, 925, 1247) if name == 'boat-pouch' else (0, 314, 627, 940, 1254)
    frames, durations = [], []
    for pose, delay in timeline:
        row, col = divmod(pose, 4)
        x, y = round(col*pitch), rows[row]
        tile = sheet.crop((x, y, round((col+1)*pitch), rows[row+1]))
        frame = Image.new('RGBA', (224, 224))
        shift = OFFSETS.get(name, (0,)*4)[col]
        size = (207, round(tile.height*207/pitch))
        offset = (8-round(shift*207/pitch), 206-round(ground[row]*207/pitch))
        frame.alpha_composite(tile.resize(size, Image.Resampling.LANCZOS), offset)
        bounds = frame.getchannel('A').point(lambda x: 255 if x >= 128 else 0).getbbox()
        assert bounds and bounds[1] > 0 and bounds[3] < 224, (name,pose,bounds)
        frames.append(frame)
        durations.append(delay)
    output = ROOT / 'docs/previews' / (name+'.gif')
    save_transparent(frames, durations, output)
    with Image.open(output) as gif:
        assert gif.info['loop'] == 0
        for idx, original in enumerate(frames):
            gif.seek(idx)
            assert gif.disposal_method == 2
            assert gif.convert('RGBA').getchannel('A').tobytes() == original.getchannel('A').point(
                lambda x: 255 if x >= 128 else 0).tobytes()
        print(name, len(frames), sum(durations))


if __name__ == '__main__':
    for clip, args in {**CLIPS, **EXTRA}.items():
        render(clip, *args)
