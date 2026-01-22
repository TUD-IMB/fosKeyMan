# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'searchandreplace.ui'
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
    QLabel, QLineEdit, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_searchandreplace(object):
    def setupUi(self, searchandreplace):
        if not searchandreplace.objectName():
            searchandreplace.setObjectName(u"searchandreplace")
        searchandreplace.resize(400, 196)
        self.layoutWidget = QWidget(searchandreplace)
        self.layoutWidget.setObjectName(u"layoutWidget")
        self.layoutWidget.setGeometry(QRect(20, 160, 351, 26))
        self.horizontalLayout = QHBoxLayout(self.layoutWidget)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.findnext_button = QPushButton(self.layoutWidget)
        self.findnext_button.setObjectName(u"findnext_button")

        self.horizontalLayout.addWidget(self.findnext_button)

        self.replace_button = QPushButton(self.layoutWidget)
        self.replace_button.setObjectName(u"replace_button")

        self.horizontalLayout.addWidget(self.replace_button)

        self.replaceall_button = QPushButton(self.layoutWidget)
        self.replaceall_button.setObjectName(u"replaceall_button")

        self.horizontalLayout.addWidget(self.replaceall_button)

        self.layoutWidget1 = QWidget(searchandreplace)
        self.layoutWidget1.setObjectName(u"layoutWidget1")
        self.layoutWidget1.setGeometry(QRect(40, 10, 311, 141))
        self.verticalLayout = QVBoxLayout(self.layoutWidget1)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(0, 0, 0, 0)
        self.find_label = QLabel(self.layoutWidget1)
        self.find_label.setObjectName(u"find_label")

        self.verticalLayout.addWidget(self.find_label)

        self.find_edit = QLineEdit(self.layoutWidget1)
        self.find_edit.setObjectName(u"find_edit")

        self.verticalLayout.addWidget(self.find_edit)

        self.replace_label = QLabel(self.layoutWidget1)
        self.replace_label.setObjectName(u"replace_label")

        self.verticalLayout.addWidget(self.replace_label)

        self.replace_edit = QLineEdit(self.layoutWidget1)
        self.replace_edit.setObjectName(u"replace_edit")

        self.verticalLayout.addWidget(self.replace_edit)

        self.column_label = QLabel(self.layoutWidget1)
        self.column_label.setObjectName(u"column_label")

        self.verticalLayout.addWidget(self.column_label)

        self.column_combo = QComboBox(self.layoutWidget1)
        self.column_combo.setObjectName(u"column_combo")

        self.verticalLayout.addWidget(self.column_combo)


        self.retranslateUi(searchandreplace)

        QMetaObject.connectSlotsByName(searchandreplace)
    # setupUi

    def retranslateUi(self, searchandreplace):
        searchandreplace.setWindowTitle(QCoreApplication.translate("searchandreplace", u"Dialog", None))
        self.findnext_button.setText(QCoreApplication.translate("searchandreplace", u"Find Next", None))
        self.replace_button.setText(QCoreApplication.translate("searchandreplace", u"Replace", None))
        self.replaceall_button.setText(QCoreApplication.translate("searchandreplace", u"Replace All", None))
        self.find_label.setText(QCoreApplication.translate("searchandreplace", u"Find", None))
        self.replace_label.setText(QCoreApplication.translate("searchandreplace", u"Replace with", None))
        self.column_label.setText(QCoreApplication.translate("searchandreplace", u"Column", None))
    # retranslateUi
