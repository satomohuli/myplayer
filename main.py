"""
Музыкальный плеер в стиле Spotify — на Kivy.
Все иконки нарисованы как векторная графика (без эмодзи-шрифтов, чтобы не
показывались квадратики-заглушки на устройствах без нужных шрифтов).
"""

import os
import random
from kivy.app import App
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.properties import (
    StringProperty, NumericProperty, BooleanProperty, ListProperty
)
from kivy.graphics import Color, RoundedRectangle, Rectangle, Triangle, Ellipse, Line
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.clock import Clock

try:
    from mutagen import File as MutagenFile
except Exception:
    MutagenFile = None

try:
    from plyer import filechooser
except Exception:
    filechooser = None

Window.clearcolor = (0.07, 0.07, 0.07, 1)


def _icon_shapes(icon, x, y, w, h):
    """Рисует простую векторную иконку внутри прямоугольника (x, y, w, h)."""
    cx, cy = x + w / 2.0, y + h / 2.0
    s = min(w, h) * 0.30

    if icon == "play":
        Triangle(points=[cx - s * 0.6, cy - s, cx - s * 0.6, cy + s, cx + s, cy])

    elif icon == "pause":
        bw = s * 0.55
        gap = s * 0.35
        Rectangle(pos=(cx - gap - bw, cy - s), size=(bw, 2 * s))
        Rectangle(pos=(cx + gap, cy - s), size=(bw, 2 * s))

    elif icon == "next":
        Triangle(points=[cx - s * 0.9, cy - s, cx - s * 0.9, cy + s, cx + s * 0.15, cy])
        Rectangle(pos=(cx + s * 0.35, cy - s), size=(s * 0.3, 2 * s))

    elif icon == "prev":
        Triangle(points=[cx + s * 0.9, cy - s, cx + s * 0.9, cy + s, cx - s * 0.15, cy])
        Rectangle(pos=(cx - s * 0.65, cy - s), size=(s * 0.3, 2 * s))

    elif icon == "shuffle":
        Line(points=[cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], width=dp(1.6))
        Line(points=[cx - s, cy + s * 0.7, cx + s, cy - s * 0.7], width=dp(1.6))
        Triangle(points=[cx + s * 0.55, cy + s * 0.9, cx + s, cy + s * 0.7, cx + s * 0.55, cy + s * 0.4])
        Triangle(points=[cx + s * 0.55, cy - s * 0.9, cx + s, cy - s * 0.7, cx + s * 0.55, cy - s * 0.4])

    elif icon == "repeat":
        Line(circle=(cx, cy, s, 30, 300), width=dp(1.8))
        Triangle(points=[cx + s * 0.5, cy + s * 0.7, cx + s * 1.05, cy + s * 0.7, cx + s * 0.78, cy + s * 1.3])

    elif icon == "volume":
        Rectangle(pos=(cx - s, cy - s * 0.35), size=(s * 0.5, s * 0.7))
        Triangle(points=[cx - s * 0.5, cy - s * 0.35, cx - s * 0.5, cy + s * 0.35, cx + s * 0.15, cy + s * 0.9])
        Triangle(points=[cx - s * 0.5, cy - s * 0.35, cx - s * 0.5, cy + s * 0.35, cx + s * 0.15, cy - s * 0.9])
        Line(circle=(cx + s * 0.35, cy, s * 0.75, -55, 55), width=dp(1.5))

    elif icon == "note":
        Ellipse(pos=(cx - s * 0.95, cy - s * 0.75), size=(s * 1.05, s * 0.85))
        Line(points=[cx + s * 0.05, cy - s * 0.35, cx + s * 0.05, cy + s * 1.15], width=dp(1.8))
        Line(points=[cx + s * 0.05, cy + s * 1.15, cx + s * 0.85, cy + s * 0.75], width=dp(1.8))


class IconButton(ButtonBehavior, Widget):
    """Кнопка с векторной иконкой и скруглённым фоном (без текста/эмодзи)."""
    icon = StringProperty("play")
    icon_color = ListProperty([1, 1, 1, 1])
    bg_color = ListProperty([0, 0, 0, 0])
    radius = NumericProperty(dp(10))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._bgc = Color(*self.bg_color)
            self._bgr = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._redraw, size=self._redraw, icon=self._redraw, icon_color=self._redraw)
        self.bind(bg_color=self._recolor)
        Clock.schedule_once(self._redraw, 0)

    def _recolor(self, *a):
        self._bgc.rgba = self.bg_color

    def _redraw(self, *a):
        self._bgr.pos = self.pos
        self._bgr.size = self.size
        self.canvas.after.clear()
        with self.canvas.after:
            Color(*self.icon_color)
            _icon_shapes(self.icon, self.x, self.y, self.width, self.height)


class IconGraphic(Widget):
    """Статичная (некликабельная) векторная иконка."""
    icon = StringProperty("note")
    icon_color = ListProperty([1, 1, 1, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, icon=self._redraw, icon_color=self._redraw)
        Clock.schedule_once(self._redraw, 0)

    def _redraw(self, *a):
        self.canvas.after.clear()
        with self.canvas.after:
            Color(*self.icon_color)
            _icon_shapes(self.icon, self.x, self.y, self.width, self.height)


class RoundedButton(ButtonBehavior, BoxLayout):
    """Кнопка со скруглённым фоном и обычным текстом внутри (Label-ребёнок в KV)."""
    bg_color = ListProperty([0.11, 0.83, 0.38, 1])
    radius = NumericProperty(dp(14))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._bgc = Color(*self.bg_color)
            self._bgr = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._redraw, size=self._redraw, bg_color=self._recolor)

    def _redraw(self, *a):
        self._bgr.pos = self.pos
        self._bgr.size = self.size

    def _recolor(self, *a):
        self._bgc.rgba = self.bg_color


KV = """
#:import dp kivy.metrics.dp

<TrackRow@BoxLayout>:
    index: 0
    title: ""
    artist: ""
    is_playing: False
    size_hint_y: None
    height: dp(60)
    padding: dp(12), dp(4)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: (0.16,0.16,0.16,1) if self.is_playing else (0,0,0,0)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]

    BoxLayout:
        size_hint_x: None
        width: dp(40)
        canvas.before:
            Color:
                rgba: 0.3,0.3,0.3,1
            Ellipse:
                pos: self.pos
                size: self.size
        IconGraphic:
            icon: "note"
            icon_color: 1,1,1,1

    BoxLayout:
        orientation: "vertical"
        Label:
            text: root.title
            bold: True
            color: (0.11,0.83,0.38,1) if root.is_playing else (1,1,1,1)
            font_size: dp(15)
            halign: "left"
            valign: "middle"
            text_size: self.size
            shorten: True
        Label:
            text: root.artist
            color: 0.6,0.6,0.6,1
            font_size: dp(12)
            halign: "left"
            valign: "middle"
            text_size: self.size
            shorten: True

    IconButton:
        size_hint_x: None
        width: dp(40)
        icon: "pause" if root.is_playing else "play"
        icon_color: 1,1,1,1
        bg_color: 0,0,0,0
        on_release: app.play_track(root.index)


<MiniPlayerBehavior>:
    size_hint_y: None
    height: dp(64)
    padding: dp(8)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: 0.12,0.12,0.12,1
        Rectangle:
            pos: self.pos
            size: self.size

    FloatLayout:
        size_hint_x: None
        width: dp(48)
        canvas.before:
            Color:
                rgba: 0.25,0.25,0.25,1
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(8)]
        Image:
            source: app.current_art
            opacity: 1 if app.current_art else 0
            allow_stretch: True
            keep_ratio: True
            size_hint: 1, 1
        IconGraphic:
            icon: "note"
            icon_color: 1,1,1,1
            opacity: 0 if app.current_art else 1

    BoxLayout:
        orientation: "vertical"
        Label:
            text: app.current_title or "Ничего не играет"
            bold: True
            color: 1,1,1,1
            font_size: dp(14)
            halign: "left"
            valign: "middle"
            text_size: self.size
            shorten: True
        Label:
            text: app.current_artist
            color: 0.6,0.6,0.6,1
            font_size: dp(11)
            halign: "left"
            valign: "middle"
            text_size: self.size
            shorten: True

    IconButton:
        size_hint_x: None
        width: dp(40)
        icon: "prev"
        icon_color: 1,1,1,1
        bg_color: 0,0,0,0
        on_release: app.prev_track()

    IconButton:
        size_hint_x: None
        width: dp(46)
        icon: "pause" if app.is_playing else "play"
        icon_color: 0.11,0.83,0.38,1
        bg_color: 0,0,0,0
        on_release: app.toggle_play()

    IconButton:
        size_hint_x: None
        width: dp(40)
        icon: "next"
        icon_color: 1,1,1,1
        bg_color: 0,0,0,0
        on_release: app.next_track()


<FullPlayer>:
    orientation: "vertical"
    padding: dp(24)
    spacing: dp(14)
    canvas.before:
        Color:
            rgba: 0.07,0.07,0.07,1
        Rectangle:
            pos: self.pos
            size: self.size

    BoxLayout:
        size_hint_y: None
        height: dp(44)
        IconButton:
            icon: "prev"
            icon_color: 1,1,1,1
            bg_color: 0,0,0,0
            size_hint_x: None
            width: dp(44)
            radius: dp(10)
            on_release: app.collapse_player()
        Label:
            text: "СЕЙЧАС ИГРАЕТ"
            bold: True
            color: 0.6,0.6,0.6,1
            font_size: dp(12)

    Widget:
        size_hint_y: None
        height: dp(10)

    FloatLayout:
        size_hint_y: None
        height: dp(280)
        canvas.before:
            Color:
                rgba: 0.2,0.2,0.2,1
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(20)]
        Image:
            source: app.current_art
            opacity: 1 if app.current_art else 0
            allow_stretch: True
            keep_ratio: True
            size_hint: 1, 1
        IconGraphic:
            icon: "note"
            icon_color: 0.8,0.8,0.8,1
            opacity: 0 if app.current_art else 1

    Widget:
        size_hint_y: None
        height: dp(16)

    Label:
        text: app.current_title or "Ничего не играет"
        bold: True
        color: 1,1,1,1
        font_size: dp(20)
        size_hint_y: None
        height: dp(30)

    Label:
        text: app.current_artist
        color: 0.6,0.6,0.6,1
        font_size: dp(14)
        size_hint_y: None
        height: dp(24)

    Slider:
        id: seek_slider
        min: 0
        max: app.track_length if app.track_length > 0 else 1
        value: app.track_position
        size_hint_y: None
        height: dp(30)
        cursor_size: dp(14), dp(14)
        on_touch_up: app.seek_to(self.value) if self.collide_point(*args[1].pos) else None

    BoxLayout:
        size_hint_y: None
        height: dp(20)
        Label:
            text: app.format_time(app.track_position)
            color: 0.6,0.6,0.6,1
            font_size: dp(11)
        Label:
            text: app.format_time(app.track_length)
            color: 0.6,0.6,0.6,1
            font_size: dp(11)
            halign: "right"
            text_size: self.size

    Widget:
        size_hint_y: None
        height: dp(10)

    BoxLayout:
        size_hint_y: None
        height: dp(74)
        spacing: dp(24)
        IconButton:
            icon: "prev"
            icon_color: 1,1,1,1
            bg_color: 0,0,0,0
            on_release: app.prev_track()
        IconButton:
            icon: "pause" if app.is_playing else "play"
            icon_color: 0.11,0.83,0.38,1
            bg_color: 0,0,0,0
            on_release: app.toggle_play()
        IconButton:
            icon: "next"
            icon_color: 1,1,1,1
            bg_color: 0,0,0,0
            on_release: app.next_track()

    Widget:
        size_hint_y: None
        height: dp(6)

    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(16)
        IconButton:
            icon: "shuffle"
            icon_color: (0.11,0.83,0.38,1) if app.shuffle_mode else (0.6,0.6,0.6,1)
            bg_color: 0,0,0,0
            on_release: app.toggle_shuffle()

        FloatLayout:
            size_hint_x: None
            width: dp(46)
            IconButton:
                icon: "repeat"
                icon_color: (0.6,0.6,0.6,1) if app.repeat_mode == "off" else (0.11,0.83,0.38,1)
                bg_color: 0,0,0,0
                on_release: app.toggle_repeat()
            Label:
                text: "1"
                font_size: dp(9)
                bold: True
                color: 0.07,0.07,0.07,1
                size_hint: None, None
                size: dp(15), dp(15)
                pos_hint: {"right": 1, "top": 1}
                opacity: 1 if app.repeat_mode == "one" else 0
                canvas.before:
                    Color:
                        rgba: 0.11,0.83,0.38,1
                    Ellipse:
                        pos: self.pos
                        size: self.size

        IconButton:
            icon: "volume"
            icon_color: 0.6,0.6,0.6,1
            bg_color: 0,0,0,0
        Slider:
            min: 0
            max: 1
            value: app.volume
            on_value: app.set_volume(self.value)


<RootWidget>:
    orientation: "vertical"

    BoxLayout:
        size_hint_y: None
        height: dp(56)
        padding: dp(12), dp(8)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: 0.05,0.05,0.05,1
            Rectangle:
                pos: self.pos
                size: self.size
        Label:
            text: "Твоя музыка"
            font_size: dp(20)
            bold: True
            color: 1,1,1,1
            halign: "left"
            text_size: self.size
        RoundedButton:
            size_hint_x: None
            width: dp(90)
            bg_color: 0.11,0.83,0.38,1
            radius: dp(18)
            on_release: app.choose_folder()
            Label:
                text: "Папка"
                bold: True
                color: 0,0,0,1

    TextInput:
        id: search_input
        hint_text: "Поиск по названию или исполнителю"
        multiline: False
        size_hint_y: None
        height: dp(42)
        padding: dp(10), dp(10)
        background_color: 0.15,0.15,0.15,1
        foreground_color: 1,1,1,1
        hint_text_color: 0.5,0.5,0.5,1
        on_text: app.filter_tracks(self.text)

    RecycleView:
        id: rv
        viewclass: "TrackRow"
        RecycleBoxLayout:
            default_size: None, dp(60)
            default_size_hint: 1, None
            size_hint_y: None
            height: self.minimum_height
            orientation: "vertical"

    BoxLayout:
        id: bottom_area
        orientation: "vertical"
        size_hint_y: None
        height: dp(64)
        MiniPlayerBehavior:
"""


class MiniPlayerBehavior(ButtonBehavior, BoxLayout):
    def on_release(self):
        App.get_running_app().expand_player()


class FullPlayer(BoxLayout):
    pass


class RootWidget(BoxLayout):
    pass


class MusicPlayerApp(App):
    tracks = ListProperty([])          # list of dicts: path, title, artist
    current_index = NumericProperty(-1)
    current_title = StringProperty("")
    current_artist = StringProperty("")
    current_art = StringProperty("")
    is_playing = BooleanProperty(False)
    track_length = NumericProperty(0)
    track_position = NumericProperty(0)
    shuffle_mode = BooleanProperty(False)
    repeat_mode = StringProperty("off")   # off / all / one
    volume = NumericProperty(1.0)

    sound = None
    music_folder = os.path.expanduser("~")

    def build(self):
        self.title = "My Player"
        Builder.load_string(KV)
        self.root_widget = RootWidget()
        self.full_player = None
        self._art_cache = {}
        self._history = []
        self._hist_pos = -1
        Clock.schedule_interval(self.update_progress, 0.5)
        default_dirs = [
            "/storage/emulated/0/Music",
            "/sdcard/Music",
            os.path.expanduser("~/Music"),
        ]
        for d in default_dirs:
            if os.path.isdir(d):
                self.music_folder = d
                break
        self.scan_folder(self.music_folder)
        return self.root_widget

    # ---------- Сканирование файлов ----------

    def choose_folder(self):
        if filechooser:
            try:
                filechooser.choose_dir(on_selection=self._on_folder_chosen)
                return
            except Exception:
                pass
        self.scan_folder(self.music_folder)

    def _on_folder_chosen(self, selection):
        if selection:
            self.music_folder = selection[0]
            self.scan_folder(self.music_folder)

    def scan_folder(self, folder):
        found = []
        exts = (".mp3", ".ogg", ".wav", ".flac", ".m4a")
        for dirpath, _, filenames in os.walk(folder):
            for fn in filenames:
                if fn.lower().endswith(exts):
                    full_path = os.path.join(dirpath, fn)
                    title, artist = self._read_tags(full_path, fn)
                    found.append({"path": full_path, "title": title, "artist": artist})
        self.tracks = found
        self._refresh_rv()

    def _read_tags(self, path, filename):
        title = os.path.splitext(filename)[0]
        artist = "Неизвестный исполнитель"
        if MutagenFile:
            try:
                audio = MutagenFile(path, easy=True)
                if audio:
                    if audio.get("title"):
                        title = audio["title"][0]
                    if audio.get("artist"):
                        artist = audio["artist"][0]
            except Exception:
                pass
        return title, artist

    def _refresh_rv(self, filtered=None):
        source = filtered if filtered is not None else list(enumerate(self.tracks))
        data = []
        for i, t in source:
            data.append({
                "index": i,
                "title": t["title"],
                "artist": t["artist"],
                "is_playing": (i == self.current_index and self.is_playing),
            })
        self.root_widget.ids.rv.data = data

    def filter_tracks(self, query):
        query = (query or "").strip().lower()
        if not query:
            self._refresh_rv()
            return
        filtered = [
            (i, t) for i, t in enumerate(self.tracks)
            if query in t["title"].lower() or query in t["artist"].lower()
        ]
        self._refresh_rv(filtered)

    # ---------- Обложки ----------

    def get_album_art(self, path):
        if path in self._art_cache:
            return self._art_cache[path]
        art_path = ""
        if MutagenFile:
            try:
                audio = MutagenFile(path)
                data = None
                ext = "jpg"
                if audio is not None and getattr(audio, "tags", None):
                    for key in list(audio.tags.keys()):
                        if str(key).startswith("APIC"):
                            apic = audio.tags[key]
                            data = apic.data
                            if apic.mime and "png" in apic.mime:
                                ext = "png"
                            break
                    if data is None and "covr" in audio.tags:
                        covr = audio.tags["covr"]
                        if covr:
                            data = bytes(covr[0])
                            try:
                                ext = "png" if covr[0].imageformat == covr[0].FORMAT_PNG else "jpg"
                            except Exception:
                                ext = "jpg"
                if data is None and hasattr(audio, "pictures") and audio.pictures:
                    pic = audio.pictures[0]
                    data = pic.data
                    ext = "png" if "png" in (pic.mime or "") else "jpg"
                if data:
                    tmp_dir = os.path.join(self.user_data_dir, "art_cache")
                    os.makedirs(tmp_dir, exist_ok=True)
                    fname = f"art_{abs(hash(path))}.{ext}"
                    fpath = os.path.join(tmp_dir, fname)
                    with open(fpath, "wb") as f:
                        f.write(data)
                    art_path = fpath
            except Exception:
                art_path = ""
        self._art_cache[path] = art_path
        return art_path

    # ---------- Воспроизведение ----------

    def play_track(self, index, record_history=True):
        if index < 0 or index >= len(self.tracks):
            return
        if self.sound:
            self.sound.stop()
            self.sound.unload()
        track = self.tracks[index]
        self.sound = SoundLoader.load(track["path"])
        if not self.sound:
            return
        self.current_index = index
        self.current_title = track["title"]
        self.current_artist = track["artist"]
        self.current_art = self.get_album_art(track["path"])
        self.sound.volume = self.volume
        self.sound.play()
        self.is_playing = True
        self.track_length = self.sound.length or 0
        if record_history:
            self._history = self._history[: self._hist_pos + 1]
            self._history.append(index)
            self._hist_pos = len(self._history) - 1
        self._refresh_rv()

    def toggle_play(self):
        if not self.sound:
            if self.tracks:
                self.play_track(0)
            return
        if self.is_playing:
            self.sound.stop()
            self.is_playing = False
        else:
            self.sound.play()
            self.is_playing = True
        self._refresh_rv()

    def next_track(self):
        if not self.tracks:
            return
        if self.repeat_mode == "one":
            self.play_track(self.current_index)
            return
        if self.shuffle_mode:
            if len(self.tracks) > 1:
                choices = [i for i in range(len(self.tracks)) if i != self.current_index]
                nxt = random.choice(choices)
            else:
                nxt = 0
            self.play_track(nxt)
            return
        nxt = self.current_index + 1
        if nxt >= len(self.tracks):
            if self.repeat_mode == "all":
                nxt = 0
            else:
                if self.sound:
                    self.sound.stop()
                self.is_playing = False
                self._refresh_rv()
                return
        self.play_track(nxt)

    def prev_track(self):
        if not self.tracks:
            return
        if self._hist_pos > 0:
            self._hist_pos -= 1
            idx = self._history[self._hist_pos]
            self.play_track(idx, record_history=False)
        else:
            prv = (self.current_index - 1) % len(self.tracks)
            self.play_track(prv)

    def toggle_shuffle(self):
        self.shuffle_mode = not self.shuffle_mode

    def toggle_repeat(self):
        order = ["off", "all", "one"]
        self.repeat_mode = order[(order.index(self.repeat_mode) + 1) % len(order)]

    def set_volume(self, value):
        self.volume = value
        if self.sound:
            self.sound.volume = value

    def seek_to(self, value):
        if self.sound:
            self.sound.seek(value)

    def update_progress(self, dt):
        if self.sound and self.is_playing:
            self.track_position = self.sound.get_pos()
            if self.track_length and self.track_position >= self.track_length - 0.5:
                self.next_track()

    def format_time(self, seconds):
        seconds = int(seconds or 0)
        m, s = divmod(seconds, 60)
        return f"{m}:{s:02d}"

    # ---------- Полноэкранный плеер ----------

    def expand_player(self):
        if self.full_player:
            return
        self.full_player = FullPlayer()
        Window.add_widget(self.full_player)

    def collapse_player(self):
        if self.full_player:
            Window.remove_widget(self.full_player)
            self.full_player = None


if __name__ == "__main__":
    MusicPlayerApp().run()
