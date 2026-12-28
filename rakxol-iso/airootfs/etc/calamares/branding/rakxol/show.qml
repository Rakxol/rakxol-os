import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation
    Timer {
        interval: 8000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#141720"
            Image {
                anchors.fill: parent
                source: "wallpaper.jpg"
                fillMode: Image.PreserveAspectCrop
                opacity: 0.55
            }
            Column {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 42
                spacing: 12
                width: parent.width * 0.58
                Image {
                    source: "logo.jpg"
                    width: 88
                    height: 88
                    fillMode: Image.PreserveAspectFit
                }
                Text {
                    text: "Bienvenido a Rakxol Arch Linux"
                    color: "#89dceb"
                    font.pixelSize: 26
                    font.bold: true
                    wrapMode: Text.WordWrap
                    width: parent.width
                }
                Text {
                    text: "Base Arch con linux-zen y linux-lts, Limine, soporte Btrfs + Snapper, y presets listos para KDE Plasma y XFCE."
                    color: "#e6edf3"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    width: parent.width
                }
            }
        }
    }
    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#141720"
            Image {
                anchors.fill: parent
                source: "sddm.jpg"
                fillMode: Image.PreserveAspectCrop
                opacity: 0.30
            }
            Column {
                anchors.centerIn: parent
                spacing: 12
                width: parent.width * 0.78
                Text {
                    text: "Listo para personalizar"
                    color: "#89dceb"
                    font.pixelSize: 26
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
                Text {
                    text: "Al entrar al escritorio abre Rakxol te da la bienvenida para explorar dotfiles, instalar apps, ajustar el kernel y ver los créditos."
                    color: "#e6edf3"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }
}
