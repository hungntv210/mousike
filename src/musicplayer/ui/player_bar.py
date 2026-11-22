from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

# Be rong toi da cua cot ten. Khong co no thi mot ten bai dai keo ca thanh
# duoi rong ra va cua so khong thu hep duoc nua.
RONG_COT_TEN = 200


def _mm_ss(ms: int) -> str:
    giay = max(0, ms) // 1000
    return f"{giay // 60}:{giay % 60:02d}"


def _bia_giu_cho(canh: int, chu: str = "") -> QPixmap:
    """Ve o giu cho bo goc khi bai hat chua co anh bia."""
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    duong = QPainterPath()
    duong.addRoundedRect(
        QRectF(0, 0, canh, canh), SO_DO["bo_goc_bia"], SO_DO["bo_goc_bia"]
    )
    p.fillPath(duong, QBrush(QColor(MAU["nen_chon"])))
    p.setPen(QColor(MAU["chu_mo"]))
    p.setFont(font_icon(14) if not chu else p.font())
    nhan = chu[:1].upper() if chu else nhan_icon("nhac")
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, nhan)
    p.end()
    return pm


class _ThanhTruot(QSlider):
    """QSlider cho bam thang vao bat ky vi tri nao tren ranh de nhay toi ngay."""

    def mousePressEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.maximum() > self.minimum()
            and self.width() > 0
        ):
            gia_tri = QStyle.sliderValueFromPosition(
                self.minimum(),
                self.maximum(),
                int(event.position().x()),
                self.width(),
            )
            self.setValue(gia_tri)
            self.sliderPressed.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.sliderReleased.emit()
        super().mouseReleaseEvent(event)


class PlayerBar(QWidget):
    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_tua = Signal(int)
    yeu_cau_am_luong = Signal(int)
    yeu_cau_ngau_nhien = Signal(bool)
    yeu_cau_lap = Signal()

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("thanh_duoi")
        self.cache = cache
        self._dang_keo = False
        self._am_luong_truoc_tat = 70

        self.anh_bia = QLabel()
        cd = SO_DO["bia_lon"]
        self.anh_bia.setFixedSize(cd, cd)
        self.anh_bia.setPixmap(_bia_giu_cho(cd))

        self.nhan_ten = QLabel("")
        f_ten = self.nhan_ten.font()
        f_ten.setWeight(f_ten.Weight.DemiBold)
        self.nhan_ten.setFont(f_ten)
        self.nhan_nghe_si = QLabel("")
        self.nhan_nghe_si.setObjectName("chu_vua")
        for n in (self.nhan_ten, self.nhan_nghe_si):
            n.setMaximumWidth(RONG_COT_TEN)

        cot_ten = QVBoxLayout()
        cot_ten.setContentsMargins(0, 0, 0, 0)
        cot_ten.setSpacing(2)
        cot_ten.addStretch(1)
        cot_ten.addWidget(self.nhan_ten)
        cot_ten.addWidget(self.nhan_nghe_si)
        cot_ten.addStretch(1)

        def _nut_phang(ten_icon: str, co: int = 13) -> QPushButton:
            n = QPushButton(nhan_icon(ten_icon))
            n.setObjectName("nut_phang")
            n.setFont(font_icon(co))
            n.setCursor(Qt.CursorShape.PointingHandCursor)
            n.setFlat(True)
            # Khong nhan tieu diem: khung tieu diem net dut quanh nut dieu
            # khien trong nhu mot loi ve.
            n.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            return n

        self.nut_truoc = _nut_phang("truoc")
        self.nut_truoc.setToolTip("Bài trước")
        self.nut_phat = QPushButton(nhan_icon("play"))
        self.nut_phat.setObjectName("nut_phat")
        self.nut_phat.setFont(font_icon(12))
        self.nut_phat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_phat.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nut_phat.setFixedSize(38, 38)
        self.nut_sau = _nut_phang("sau")
        self.nut_sau.setToolTip("Bài sau")

        self.nut_ngau_nhien = _nut_phang("ngau_nhien", 12)
        self.nut_ngau_nhien.setCheckable(True)
        self.nut_ngau_nhien.setToolTip("Phát ngẫu nhiên")
        self.nut_lap = _nut_phang("lap", 12)
        self.nut_lap.setCheckable(True)
        self.nut_lap.setToolTip("Lặp: tắt")

        # Giu ten thuoc tinh nhan_loa de tuong thich test, nhung nay bam duoc
        # de tat/mo tieng nhanh.
        self.nhan_loa = _nut_phang("loa", 12)
        self.nhan_loa.setToolTip("Tắt tiếng")
        self.nhan_loa.clicked.connect(self._on_bam_loa)

        self.nhan_vi_tri = QLabel("0:00")
        self.nhan_vi_tri.setObjectName("chu_mo")
        self.nhan_tong = QLabel("0:00")
        self.nhan_tong.setObjectName("chu_mo")
        for n in (self.nhan_vi_tri, self.nhan_tong):
            f = n.font()
            f.setPointSize(CO_CHU["rat_nho"])
            n.setFont(f)
            n.setFixedWidth(38)
        self.nhan_vi_tri.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self.thanh_tua = _ThanhTruot(Qt.Orientation.Horizontal)
        self.thanh_tua.setRange(0, 0)
        self.thanh_tua.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_tua.sliderPressed.connect(self._on_bam_thanh_tua)
        self.thanh_tua.sliderReleased.connect(self._on_tha_thanh_tua)

        self.thanh_am_luong = _ThanhTruot(Qt.Orientation.Horizontal)
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setFixedWidth(80)
        self.thanh_am_luong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_am_luong.valueChanged.connect(self._on_doi_am_luong)

        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)
        self.nut_lap.clicked.connect(self.yeu_cau_lap)
        self.nut_ngau_nhien.toggled.connect(self.yeu_cau_ngau_nhien)

        cum_nut = QHBoxLayout()
        cum_nut.setContentsMargins(0, 0, 0, 0)
        cum_nut.setSpacing(SO_DO["le_nho"])
        cum_nut.addStretch(1)
        cum_nut.addWidget(self.nut_truoc)
        cum_nut.addWidget(self.nut_phat)
        cum_nut.addWidget(self.nut_sau)
        cum_nut.addStretch(1)

        hang_tua = QHBoxLayout()
        hang_tua.setContentsMargins(0, 0, 0, 0)
        hang_tua.setSpacing(SO_DO["le_nho"])
        hang_tua.addWidget(self.nhan_vi_tri)
        hang_tua.addWidget(self.thanh_tua, 1)
        hang_tua.addWidget(self.nhan_tong)

        cot_giua = QVBoxLayout()
        cot_giua.setContentsMargins(0, 0, 0, 0)
        cot_giua.setSpacing(2)
        cot_giua.addLayout(cum_nut)
        cot_giua.addLayout(hang_tua)

        cum_phai = QHBoxLayout()
        cum_phai.setContentsMargins(0, 0, 0, 0)
        cum_phai.setSpacing(SO_DO["le_nho"])
        cum_phai.addStretch(1)
        cum_phai.addWidget(self.nut_ngau_nhien)
        cum_phai.addWidget(self.nut_lap)
        cum_phai.addWidget(self.nhan_loa)
        cum_phai.addWidget(self.thanh_am_luong)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(
            SO_DO["le"], SO_DO["le_nho"], SO_DO["le"], SO_DO["le_nho"]
        )
        hang.setSpacing(SO_DO["le"])
        hang.addWidget(self.anh_bia)
        hang.addLayout(cot_ten, 0)
        hang.addLayout(cot_giua, 4)
        hang.addLayout(cum_phai, 0)
        self.setFixedHeight(SO_DO["thanh_duoi_cao"])

    def _cap_nhat_icon_loa(self, muc: int) -> None:
        if muc <= 0:
            self.nhan_loa.setText(nhan_icon("loa_tat"))
            self.nhan_loa.setToolTip("Bật tiếng")
        else:
            self.nhan_loa.setText(nhan_icon("loa"))
            self.nhan_loa.setToolTip("Tắt tiếng")

    def _on_doi_am_luong(self, muc: int) -> None:
        if muc > 0:
            self._am_luong_truoc_tat = muc
        self._cap_nhat_icon_loa(muc)
        self.yeu_cau_am_luong.emit(muc)

    def _on_bam_loa(self) -> None:
        if self.thanh_am_luong.value() > 0:
            self._am_luong_truoc_tat = self.thanh_am_luong.value()
            self.thanh_am_luong.setValue(0)
        else:
            self.thanh_am_luong.setValue(max(10, self._am_luong_truoc_tat))

    def _on_bam_thanh_tua(self) -> None:
        self._dang_keo = True

    def _on_tha_thanh_tua(self) -> None:
        self._dang_keo = False
        self.yeu_cau_tua.emit(self.thanh_tua.value())

    def _cat_chu(self, nhan: QLabel, chu: str) -> None:
        """Cat bot chu cho vua cot ten.

        Khong cat thi mot ten bai dai se keo ca thanh duoi rong ra, va cua so
        khong thu hep duoc nua.
        """
        nhan.setText(
            nhan.fontMetrics().elidedText(
                chu, Qt.TextElideMode.ElideRight, RONG_COT_TEN
            )
        )
        nhan.setToolTip(chu)

    def dat_bai(self, track) -> None:
        cd = SO_DO["bia_lon"]
        if track is None:
            self.nhan_ten.setText("")
            self.nhan_ten.setToolTip("")
            self.nhan_nghe_si.setText("")
            self.nhan_nghe_si.setToolTip("")
            self.anh_bia.setPixmap(_bia_giu_cho(cd))
            return
        self._cat_chu(self.nhan_ten, track.title)
        self._cat_chu(self.nhan_nghe_si, track.artist)
        pm = self.cache.lay_bo_goc(track.cover_path, cd, cd, SO_DO["bo_goc_bia"])
        if pm is not None:
            self.anh_bia.setPixmap(pm)
        else:
            self.anh_bia.setPixmap(_bia_giu_cho(cd, track.title))

    def dat_trang_thai(self, trang_thai: str) -> None:
        self.nut_phat.setText(
            nhan_icon("pause") if trang_thai == "playing" else nhan_icon("play")
        )

    def dat_vi_tri(self, ms: int) -> None:
        # Trong luc nguoi dung dang keo thi bo qua, neu khong con truot se bi
        # giat ve cho cu moi lan Playback bao vi tri.
        if self._dang_keo:
            return
        self.thanh_tua.setValue(int(ms))
        self.nhan_vi_tri.setText(_mm_ss(int(ms)))

    def dat_thoi_luong(self, ms: int) -> None:
        self.thanh_tua.setRange(0, int(ms))
        self.nhan_tong.setText(_mm_ss(int(ms)))

    def dat_am_luong(self, muc: int) -> None:
        # Chan tin hieu de khong thanh vong: dat gia tri -> bao doi -> dat lai.
        gia_tri = int(muc)
        if gia_tri > 0:
            self._am_luong_truoc_tat = gia_tri
        self.thanh_am_luong.blockSignals(True)
        self.thanh_am_luong.setValue(gia_tri)
        self.thanh_am_luong.blockSignals(False)
        self._cap_nhat_icon_loa(gia_tri)

    def dat_che_do(self, shuffle: bool, repeat: str) -> None:
        self.nut_ngau_nhien.blockSignals(True)
        self.nut_ngau_nhien.setChecked(bool(shuffle))
        self.nut_ngau_nhien.blockSignals(False)

        # Nut lap co checkable nen setChecked phat toggled - phai chan, neu
        # khong thi cap nhat giao dien se tro thanh mot lan bam gia.
        self.nut_lap.blockSignals(True)
        self.nut_lap.setText(
            nhan_icon("lap_mot") if repeat == "one" else nhan_icon("lap")
        )
        self.nut_lap.setChecked(repeat in ("one", "all"))
        self.nut_lap.setToolTip(
            {"off": "Lặp: tắt", "one": "Lặp một bài", "all": "Lặp tất cả"}.get(
                repeat, f"Lặp: {repeat}"
            )
        )
        self.nut_lap.blockSignals(False)
