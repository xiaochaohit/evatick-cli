# Third-party notices

EVA CLI is distributed under the MIT License in `LICENSE`. Python package
dependencies are normally installed separately. The native executables shipped
in the npm platform packages bundle CPython, Click, and the PyInstaller
bootloader; their licenses continue to apply.

The npm platform packages reproduce the applicable license texts in their
`licenses` directory.

| Dependency | Use | License |
| --- | --- | --- |
| [Click](https://github.com/pallets/click) | EVA Tick CLI command-line interface | BSD-3-Clause |
| [Apache Arrow / PyArrow](https://github.com/apache/arrow) | Optional Parquet export | Apache-2.0 |
| [CPython](https://www.python.org/) | Runtime bundled in native npm executables | Python-2.0 |
| [PyInstaller](https://pyinstaller.org/) | Native executable bootloader and build tooling | GPL-2.0-or-later with Bootloader Exception |
