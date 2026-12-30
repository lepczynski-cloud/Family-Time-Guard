# Third-Party Notices

Family Time Guard application code uses the Python standard library and the Go standard library.

## Python

The Windows installer downloads the official embedded Python distribution from python.org and verifies the configured SHA-256 checksum before use. Python is distributed under the Python Software Foundation License and related licenses included with the official Python distribution.

Linux installations use the Python package supplied by the selected Linux distribution.

## OpenSSL

OpenSSL is used during installation or tests to create a local self-signed certificate. Linux package dependencies are supplied by the Linux distribution. OpenSSL is governed by its own license.

## Operating-system components

The application integrates with Windows services and session APIs, and with Linux `systemd`, `systemd-logind`, XDG autostart, and standard package tools. These components are not part of this repository and retain their own licenses.
