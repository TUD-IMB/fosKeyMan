# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'tare_viewer.ui'
##
## Created by: Qt User Interface Compiler version 6.10.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout,
    QLabel, QScrollBar, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)

class Ui_TareViewerDialog(object):
    def setupUi(self, TareViewerDialog):
        if not TareViewerDialog.objectName():
            TareViewerDialog.setObjectName(u"TareViewerDialog")
        TareViewerDialog.resize(564, 432)
        self.verticalLayout = QVBoxLayout(TareViewerDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.label_2 = QLabel(TareViewerDialog)
        self.label_2.setObjectName(u"label_2")

        self.horizontalLayout.addWidget(self.label_2)

        self.horizontalSpacer = QSpacerItem(238, 18, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.label = QLabel(TareViewerDialog)
        self.label.setObjectName(u"label")

        self.horizontalLayout.addWidget(self.label)

        self.comboBox = QComboBox(TareViewerDialog)
        self.comboBox.addItem("")
        self.comboBox.setObjectName(u"comboBox")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(1)
        sizePolicy.setHeightForWidth(self.comboBox.sizePolicy().hasHeightForWidth())
        self.comboBox.setSizePolicy(sizePolicy)

        self.horizontalLayout.addWidget(self.comboBox)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.plotContainer = QWidget(TareViewerDialog)
        self.plotContainer.setObjectName(u"plotContainer")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(3)
        sizePolicy1.setHeightForWidth(self.plotContainer.sizePolicy().hasHeightForWidth())
        self.plotContainer.setSizePolicy(sizePolicy1)

        self.verticalLayout.addWidget(self.plotContainer)

        self.plotScrollBar = QScrollBar(TareViewerDialog)
        self.plotScrollBar.setObjectName(u"plotScrollBar")
        self.plotScrollBar.setOrientation(Qt.Orientation.Horizontal)

        self.verticalLayout.addWidget(self.plotScrollBar)


        self.retranslateUi(TareViewerDialog)

        QMetaObject.connectSlotsByName(TareViewerDialog)
    # setupUi

    def retranslateUi(self, TareViewerDialog):
        TareViewerDialog.setWindowTitle(QCoreApplication.translate("TareViewerDialog", u"Dialog", None))
        self.label_2.setText(QCoreApplication.translate("TareViewerDialog", u"Tare Readings", None))
        self.label.setText(QCoreApplication.translate("TareViewerDialog", u"Display Range:", None))
        self.comboBox.setItemText(0, QCoreApplication.translate("TareViewerDialog", u"All Data", None))

    # retranslateUi
