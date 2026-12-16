import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons

Item {
  id: root

  property var shell: null
  property var manifest: null

  readonly property string home: Quickshell.env("HOME")
  readonly property string watcherScript: home + "/.config/omarchy/plugins/utopian-scholastic.chrome/watch_windows.py"

  property string currentTheme: ""
  property var visibleWindows: []
  property var fullscreenMonitors: []
  property int windowSerial: 0

  readonly property bool utopianActive: currentTheme === "utopian-scholastic" || currentTheme === "utopian-scholastic-dark"
  readonly property string assetsDir: home + "/.config/omarchy/themes/" + (currentTheme === "utopian-scholastic-dark" ? "utopian-scholastic-dark" : "utopian-scholastic") + "/assets"

  readonly property int barHeight: Style.bar && Style.bar.sizeHorizontal > 0
    ? Style.bar.sizeHorizontal : 30

  function assetUrl(name) {
    return "file://" + assetsDir + "/" + name
  }

  function normalizeSlug(raw) {
    return String(raw || "").trim().toLowerCase().replace(/\s+/g, "-")
  }

  function applyWatcherLine(line) {
    var text = String(line || "").trim()
    if (!text) return
    try {
      var data = JSON.parse(text)
      if (data.theme !== undefined) root.currentTheme = root.normalizeSlug(data.theme)
      if (Array.isArray(data.fullscreenMonitors)) {
        root.fullscreenMonitors = data.fullscreenMonitors
      }
      if (Array.isArray(data.windows)) {
        root.visibleWindows = data.windows
        root.windowSerial += 1
      }
    } catch (e) {}
  }

  Connections {
    target: Commons.Color
    function onBackgroundChanged() {
      themeProbe.running = false
      themeProbe.running = true
    }
  }

  Process {
    id: themeProbe
    command: ["bash", "-c", "cat ~/.local/state/omarchy/current/theme.name 2>/dev/null"]
    stdout: StdioCollector {
      onStreamFinished: {
        root.currentTheme = root.normalizeSlug(text)
      }
    }
  }

  Process {
    id: hyprWatcher
    running: true
    command: ["python3", "-u", root.watcherScript]
    stdout: SplitParser {
      onRead: function(line) {
        root.applyWatcherLine(line)
      }
    }
    onExited: restartTimer.restart()
  }

  Timer {
    id: restartTimer
    interval: 2000
    onTriggered: hyprWatcher.running = true
  }

  Component.onCompleted: {
    themeProbe.running = true
  }

  // =========================================================================
  // 1. SUBTLE CARTOGRAPHIC VIEWPORT REGISTRATION CORNERS (WlrLayer.Bottom)
  //    Click-through atlas plate brackets pinning the desktop corners.
  // =========================================================================
  Variants {
    model: Quickshell.screens

    PanelWindow {
      required property var modelData

      screen: modelData
      visible: root.utopianActive
      color: "transparent"
      exclusionMode: ExclusionMode.Ignore
      focusable: false
      anchors { top: true; bottom: true; left: true; right: true }

      WlrLayershell.namespace: "utopian-scholastic-viewport"
      WlrLayershell.layer: WlrLayer.Bottom
      WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
      mask: Region {}

      Item {
        anchors.fill: parent
        anchors.topMargin: root.barHeight + 6
        anchors.leftMargin: 6
        anchors.rightMargin: 6
        anchors.bottomMargin: 6
        opacity: 0.42

        Repeater {
          model: [
            { ax: 0, ay: 0, rot: 0 },
            { ax: 1, ay: 0, rot: 90 },
            { ax: 1, ay: 1, rot: 180 },
            { ax: 0, ay: 1, rot: 270 }
          ]
          Image {
            required property var modelData
            width: 38
            height: 38
            x: modelData.ax === 0 ? 0 : parent.width - width
            y: modelData.ay === 0 ? 0 : parent.height - height
            rotation: modelData.rot
            transformOrigin: Item.Center
            source: root.assetUrl("eyewitness_corner.png")
            sourceSize: Qt.size(128, 128)
            smooth: true
            mipmap: true
          }
        }
      }
    }
  }

  // =========================================================================
  // 2. DORLING KINDERSLEY EYEWITNESS TOP BAR SPECTRUM FRIEZE (WlrLayer.Top)
  //    Click-through prism spectrum band along the bottom of the obsidian bar.
  // =========================================================================
  Variants {
    model: Quickshell.screens

    PanelWindow {
      required property var modelData

      screen: modelData
      readonly property string monName: modelData ? modelData.name : ""
      readonly property bool monFullscreen: {
        var _rev = root.windowSerial
        var fs = root.fullscreenMonitors || []
        return fs.indexOf(monName) >= 0
      }

      visible: root.utopianActive && !monFullscreen
      color: "transparent"
      exclusionMode: ExclusionMode.Ignore
      focusable: false
      anchors { top: true; left: true; right: true }
      implicitHeight: root.barHeight + 3

      WlrLayershell.namespace: "utopian-scholastic-bar-frieze"
      WlrLayershell.layer: WlrLayer.Top
      WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
      mask: Region {}

      // Crisp warm-ivory micro-rule along the top edge of the DK bar
      Rectangle {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 1
        color: "#48FAF8F2"
      }

      // Luminous Utopian Scholastic Discovery Spectrum Ribbon along bar bottom
      Image {
        anchors.left: parent.left
        anchors.right: parent.right
        y: root.barHeight - 2
        height: 4.5
        source: root.assetUrl("eyewitness_bar_ribbon.png")
        fillMode: Image.TileHorizontally
        smooth: true
        opacity: 0.96
      }
    }
  }

  // =========================================================================
  // 3. LIVE ASTROLABE REGISTRATION BRACKETS & OPEN-BOOK CREST ON WINDOWS
  //    Click-through museum-plate framing over every visible non-fullscreen
  //    window; focused window gets the DK open-book & crimson bookmark crest.
  // =========================================================================
  Variants {
    model: Quickshell.screens

    PanelWindow {
      id: winFramePanel
      required property var modelData

      screen: modelData
      readonly property string monName: modelData ? modelData.name : ""
      readonly property var monWindows: {
        var _rev = root.windowSerial
        var out = []
        var list = root.visibleWindows || []
        for (var i = 0; i < list.length; i++) {
          if (list[i] && list[i].monitor === monName) out.push(list[i])
        }
        return out
      }

      visible: root.utopianActive
      color: "transparent"
      exclusionMode: ExclusionMode.Ignore
      focusable: false
      anchors { top: true; bottom: true; left: true; right: true }

      WlrLayershell.namespace: "utopian-scholastic-window-frame"
      WlrLayershell.layer: WlrLayer.Top
      WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
      mask: Region {}

      Repeater {
        model: winFramePanel.monWindows

        Item {
          id: frameContainer
          required property var modelData
          readonly property bool isFocused: !!modelData.focused

          x: modelData.x
          y: modelData.y
          width: modelData.w
          height: modelData.h

          readonly property int cornerSize: isFocused
            ? Math.min(44, Math.max(28, Math.round(Math.min(width, height) * 0.065)))
            : Math.min(32, Math.max(22, Math.round(Math.min(width, height) * 0.05)))
          readonly property int overhang: isFocused ? 4 : 3
          readonly property real cornerAlpha: isFocused ? 0.94 : 0.45

          // Whisper-crisp inner brass plate rule on the focused window
          Rectangle {
            visible: frameContainer.isFocused
            anchors.fill: parent
            anchors.margins: 1
            color: "transparent"
            border.width: 1
            border.color: "#38D49622"
            radius: 5
          }

          // Four Astrolabe & Cartographic Registration Corner Brackets
          Image {
            x: -frameContainer.overhang
            y: -frameContainer.overhang
            width: frameContainer.cornerSize
            height: frameContainer.cornerSize
            source: root.assetUrl("eyewitness_corner.png")
            sourceSize: Qt.size(128, 128)
            smooth: true
            mipmap: true
            opacity: frameContainer.cornerAlpha
          }
          Image {
            x: frameContainer.width - width + frameContainer.overhang
            y: -frameContainer.overhang
            width: frameContainer.cornerSize
            height: frameContainer.cornerSize
            rotation: 90
            transformOrigin: Item.Center
            source: root.assetUrl("eyewitness_corner.png")
            sourceSize: Qt.size(128, 128)
            smooth: true
            mipmap: true
            opacity: frameContainer.cornerAlpha
          }
          Image {
            x: frameContainer.width - width + frameContainer.overhang
            y: frameContainer.height - height + frameContainer.overhang
            width: frameContainer.cornerSize
            height: frameContainer.cornerSize
            rotation: 180
            transformOrigin: Item.Center
            source: root.assetUrl("eyewitness_corner.png")
            sourceSize: Qt.size(128, 128)
            smooth: true
            mipmap: true
            opacity: frameContainer.cornerAlpha
          }
          Image {
            x: -frameContainer.overhang
            y: frameContainer.height - height + frameContainer.overhang
            width: frameContainer.cornerSize
            height: frameContainer.cornerSize
            rotation: 270
            transformOrigin: Item.Center
            source: root.assetUrl("eyewitness_corner.png")
            sourceSize: Qt.size(128, 128)
            smooth: true
            mipmap: true
            opacity: frameContainer.cornerAlpha
          }

          // Dorling Kindersley Open-Book & Bookmark Crest centered atop focused windows
          Image {
            visible: frameContainer.isFocused && frameContainer.width >= 340 && frameContainer.y >= root.barHeight + 4
            readonly property real crestW: Math.min(180, frameContainer.width * 0.24)
            width: crestW
            height: crestW * (32.0 / 240.0)
            x: Math.round((frameContainer.width - width) / 2)
            y: -Math.round(height * 0.48)
            source: root.assetUrl("eyewitness_crest.png")
            sourceSize: Qt.size(240, 32)
            smooth: true
            mipmap: true
            opacity: 0.96
          }
        }
      }
    }
  }
}
