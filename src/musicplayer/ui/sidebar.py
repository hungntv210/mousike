"""Thanh ben.

Truoc ban nay day la mot QListWidget voi ba dong chu tran: khong bieu tuong,
khong dau, khong phan nhom.

Moi muc la mot QPushButton chua hai QLabel - mot cho glyph, mot cho chu. Ly do
khong nhet ca hai vao text() cua nut: glyph MDL2 va chu thuong can HAI ho font
khac nhau, ma mot QPushButton chi co mot font. Ghep chung se ra chu dung va
glyph la o vuong rong.

Mau cua muc dang chon dat bang code chu khong bang QSS: QSS khong noi duoc
"khi nut cha dang checked thi doi mau con", va lam vong qua thuoc tinh dong
thi phai goi polish lai tay - phuc tap hon chinh viec no thay the.
"""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPalette, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.logo import pixmap_logo
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

# (khoa, nhan hien ra, ten bieu tuong)
MUC = (
    ("tat_ca", "Tất cả bài hát", "nhac"),
    ("gan_day", "Nghe gần đây", "gan_day"),
    ("dang_tai", "Đang tải", "tai"),
    ("cai_dat", "Cài đặt", "cai_dat"),
)

CO_DAU = 28
# Khung anh bia trong goc nho "Dang phat" - ti le ~16:9 khop thumbnail YouTube,
# nam gon trong thanh ben 200px ma khong lam tang be rong hay chieu cao toi thieu.
RONG_BIA_THE = 160
CAO_BIA_THE = 82


def _bia_the_giu_cho(chu: str = "") -> QPixmap:
    pm = QPixmap(RONG_BIA_THE, CAO_BIA_THE)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(0, 0, RONG_BIA_THE, CAO_BIA_THE), 8, 8)
    p.fillPath(duong, QBrush(QColor(MAU["nen_chon"])))
    p.setPen(QColor(MAU["chu_mo"]))
    p.setFont(font_icon(20) if not chu else p.font())
    p.drawText(
        pm.rect(),
        Qt.AlignmentFlag.AlignCenter,
        chu[:1].upper() if chu else nhan_icon("nhac"),
    )
    p.end()
    return pm


class Sidebar(QWidget):
    da_chon = Signal(str)

    def __init__(self, cache=None, parent=None):
        super().__init__(parent)
        self.cache = cache
        self.setObjectName("sidebar")
        self.setFixedWidth(SO_DO["sidebar_rong"])

        self.nhan_logo = QLabel()
        self.nhan_logo.setPixmap(pixmap_logo(CO_DAU))
        self.nhan_logo.setFixedSize(CO_DAU, CO_DAU)

        self.nhan_ten_app = QLabel("Mousike")
        self.nhan_ten_app.setObjectName("ten_app")

        hang_dau = QHBoxLayout()
        hang_dau.setContentsMargins(
            SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"]
        )
        hang_dau.setSpacing(SO_DO["le_nho"])
        hang_dau.addWidget(self.nhan_logo)
        hang_dau.addWidget(self.nhan_ten_app, 1)

        self._nut: dict[str, QPushButton] = {}
        self._nhan_icon: dict[str, QLabel] = {}
        self._nhan_chu: dict[str, QLabel] = {}
        self._khoa_dang_chon = MUC[0][0]
        self.nhan_badge_tai: QLabel | None = None

        cot_muc = QVBoxLayout()
        cot_muc.setContentsMargins(SO_DO["le_nho"], 0, SO_DO["le_nho"], 0)
        cot_muc.setSpacing(2)
        for khoa, nhan, ten_icon in MUC[:-1]:
            cot_muc.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        # Goc nho "Dang phat" dat gon tren nut Cai dat: giu lai khung anh bia
        # 16:9 dep mat nhung khong an them mot pixel chieu ngang nao cua cua so.
        self.the_dang_phat = self._tao_the_dang_phat()
        self.the_dang_phat.setVisible(False)
        boc_the = QVBoxLayout()
        boc_the.setContentsMargins(SO_DO["le_nho"], 0, SO_DO["le_nho"], 0)
        boc_the.addWidget(self.the_dang_phat)

        # Cai dat tach khoi ba muc kia va day xuong day: no khong phai mot cho
        # de xem nhac, gop chung vao la bat mat tim moi lan.
        cot_duoi = QVBoxLayout()
        cot_duoi.setContentsMargins(
            SO_DO["le_nho"], 0, SO_DO["le_nho"], SO_DO["le_nho"]
        )
        khoa, nhan, ten_icon = MUC[-1]
        cot_duoi.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le_nho"])
        goc.addLayout(hang_dau)
        goc.addLayout(cot_muc)
        goc.addStretch(1)
        goc.addLayout(boc_the)
        goc.addLayout(cot_duoi)

        self._to_mau()

    def _tao_the_dang_phat(self) -> QWidget:
        the = QWidget()
        the.setObjectName("the_dang_phat")

        self.nhan_tieu_de_the = QLabel("ĐANG PHÁT")
        self.nhan_tieu_de_the.setObjectName("nhan_dang_phat_nho")

        self.bia_the = QLabel()
        self.bia_the.setFixedSize(RONG_BIA_THE, CAO_BIA_THE)
        self.bia_the.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.ten_the = QLabel("")
        self.ten_the.setObjectName("ten_dang_phat_nho")
        self.ten_the.setMaximumWidth(RONG_BIA_THE)

        self.nghe_si_the = QLabel("")
        self.nghe_si_the.setObjectName("nghe_si_dang_phat_nho")
        self.nghe_si_the.setMaximumWidth(RONG_BIA_THE)

        cot = QVBoxLayout(the)
        cot.setContentsMargins(10, 8, 10, 8)
        cot.setSpacing(4)
        cot.addWidget(self.nhan_tieu_de_the)
        cot.addWidget(self.bia_the)
        cot.addWidget(self.ten_the)
        cot.addWidget(self.nghe_si_the)
        return the

    def _tao_muc(self, khoa: str, nhan: str, ten_icon: str) -> QPushButton:
        nut = QPushButton()
        nut.setObjectName("muc_sidebar")
        nut.setCheckable(True)
        nut.setMinimumHeight(34)
        nut.setCursor(Qt.CursorShape.PointingHandCursor)
        nut.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        nut.setChecked(khoa == self._khoa_dang_chon)

        nhan_bt = QLabel(nhan_icon(ten_icon))
        nhan_bt.setObjectName("nhan_icon")
        nhan_bt.setFont(font_icon(CO_CHU["nho"]))
        nhan_bt.setFixedWidth(22)
        nhan_bt.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        nhan_chu = QLabel(nhan)
        nhan_chu.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        hang = QHBoxLayout(nut)
        hang.setContentsMargins(SO_DO["le"], 5, SO_DO["le"], 5)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(nhan_bt)
        hang.addWidget(nhan_chu, 1)

        if khoa == "dang_tai":
            badge = QLabel("")
            badge.setObjectName("badge_tai")
            badge.setFixedHeight(18)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            badge.setVisible(False)
            hang.addWidget(badge)
            self.nhan_badge_tai = badge

        nut.clicked.connect(lambda _=False, k=khoa: self._on_bam(k))
        self._nut[khoa] = nut
        self._nhan_icon[khoa] = nhan_bt
        self._nhan_chu[khoa] = nhan_chu
        return nut

    def dat_badge_tai(self, so_dang_tai: int, so_loi: int = 0) -> None:
        """Hien so bai dang cho/dang tai (hoac so bai loi) tren muc Dang tai."""
        badge = self.nhan_badge_tai
        if badge is None:
            return
        if so_dang_tai > 0:
            ten_cu = badge.objectName()
            badge.setObjectName("badge_tai")
            badge.setText(str(so_dang_tai))
            badge.setVisible(True)
            if ten_cu != "badge_tai":
                badge.style().unpolish(badge)
                badge.style().polish(badge)
        elif so_loi > 0:
            ten_cu = badge.objectName()
            badge.setObjectName("badge_tai_loi")
            badge.setText(f"!{so_loi}")
            badge.setVisible(True)
            if ten_cu != "badge_tai_loi":
                badge.style().unpolish(badge)
                badge.style().polish(badge)
        else:
            badge.setText("")
            badge.setVisible(False)

    def dat_bai_dang_phat(self, track) -> None:
        if track is None:
            self.the_dang_phat.setVisible(False)
            self.ten_the.setText("")
            self.nghe_si_the.setText("")
            return
        self.ten_the.setText(
            self.ten_the.fontMetrics().elidedText(
                track.title, Qt.TextElideMode.ElideRight, RONG_BIA_THE
            )
        )
        self.ten_the.setToolTip(track.title)
        self.nghe_si_the.setText(
            self.nghe_si_the.fontMetrics().elidedText(
                track.artist, Qt.TextElideMode.ElideRight, RONG_BIA_THE
            )
        )
        self.nghe_si_the.setToolTip(track.artist)
        pm = (
            self.cache.lay_bo_goc(track.cover_path, RONG_BIA_THE, CAO_BIA_THE, 8.0)
            if self.cache is not None
            else None
        )
        self.bia_the.setPixmap(pm if pm is not None else _bia_the_giu_cho(track.title))
        self.the_dang_phat.setVisible(True)

    def _on_bam(self, khoa: str) -> None:
        self.chon(khoa)
        self.da_chon.emit(khoa)

    def _to_mau(self) -> None:
        for khoa in self._nut:
            mau = MAU["nhan"] if khoa == self._khoa_dang_chon else MAU["chu_vua"]
            for nhan in (self._nhan_icon[khoa], self._nhan_chu[khoa]):
                bang = QPalette(nhan.palette())
                bang.setColor(QPalette.ColorRole.WindowText, QColor(mau))
                nhan.setPalette(bang)

    def chon(self, khoa: str) -> None:
        """Dat muc dang chon ma KHONG phat tin hieu.

        Cua so chinh goi ham nay de dong bo giao dien sau khi tu doi trang.
        Phat tin hieu o day se thanh mot lan bam gia va goi vong lai doi_muc.
        """
        if khoa not in self._nut:
            return
        self._khoa_dang_chon = khoa
        for k, nut in self._nut.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._to_mau()

    def bo_chon_het(self) -> None:
        """Khong muc nao sang. Dung khi dang o trang Tim nhac."""
        self._khoa_dang_chon = ""
        for nut in self._nut.values():
            nut.blockSignals(True)
            nut.setChecked(False)
            nut.blockSignals(False)
        self._to_mau()

    def khoa_dang_chon(self) -> str:
        return self._khoa_dang_chon

    def khoa_cac_muc(self) -> list[str]:
        return [khoa for khoa, _, _ in MUC]
