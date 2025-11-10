FROM docker.io/rockylinux:8

RUN dnf -y update && \
    dnf -y install python39 python39-pip python39-devel \
    qt5-qtbase-devel gcc gcc-c++ make && \
    python3.9 -m pip install --upgrade pip && \
    python3.9 -m pip install pyinstaller PyQt5 PyYAML