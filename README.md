# Directory Validator (dirval) 📂✅
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-blue?logo=github)](https://github.com/sponsors/kevinveenbirkenbach) 
[![Patreon](https://img.shields.io/badge/Support-Patreon-orange?logo=patreon)](https://www.patreon.com/c/kevinveenbirkenbach)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20Coffee-Funding-yellow?logo=buymeacoffee)](https://buymeacoffee.com/kevinveenbirkenbach)
[![PayPal](https://img.shields.io/badge/Donate-PayPal-blue?logo=paypal)](https://s.veen.world/paypaldonate)
[![Tests](https://github.com/kevinveenbirkenbach/directory-validator/actions/workflows/tests.yml/badge.svg)](https://github.com/kevinveenbirkenbach/directory-validator/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/kevinveenbirkenbach/directory-validator.svg?style=social)](https://github.com/kevinveenbirkenbach/directory-validator/stargazers)
[![Tests](https://github.com/kevinveenbirkenbach/directory-validator/actions/workflows/tests.yml/badge.svg)](https://github.com/kevinveenbirkenbach/directory-validator/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/dirval.svg)](https://pypi.org/project/dirval/)
[![Python versions](https://img.shields.io/pypi/pyversions/dirval.svg)](https://pypi.org/project/dirval/)

Directory Validator is a Python utility that creates and verifies a unique hash stamp for a directory. This stamp, saved as a JSON file, represents the directory’s structure (relative paths, excluding the stamp file itself) and, on request, the contents of its files and links, allowing you to detect changes in the directory.

## 🛠 Features

- **Stamp Creation:** Generate a deterministic SHA-256 hash from all relative paths (files and subdirectories).
- **Content Hash:** With `--stamp-content`, store a second SHA-256 hash over the contents of all files and the targets of all links.
- **Validation:** Recalculate the hashes to determine if any files or directories have changed.
- **Exclusion Handling:** Automatically ignores the stamp file (`directory_stemp.json`) in the directory root.
- **Simple CLI Interface:** Easily create or validate stamps via command-line options.

## 📥 Installation

Install Directory Validator directly from **PyPI**:

```bash
pip install dirval
```

For a user-local installation (recommended if you don’t use virtual environments):

```bash
pip install --user dirval
```

For development or editable installs:

```bash
git clone https://github.com/kevinveenbirkenbach/directory-validator.git
cd directory-validator
pip install -e .
```

After installation, the `dirval` command will be available in your shell.

## 🚀 Usage

### Create a Directory Stamp

Generate a stamp (hash and timestamp) for a directory.
The stamp is saved as `directory_stemp.json` inside the directory.

```bash
dirval <path_to_directory> --stamp
```

Example:

```bash
dirval ./my-folder --stamp
```

Such a stamp covers the names only. To cover the contents too, use:

```bash
dirval ./my-folder --stamp-content
```

This reads every file once, and so does each later validation of that stamp.

### Validate a Directory

Compare the current directory state against the stored stamp to check for any modifications.

```bash
dirval <path_to_directory> --validate
```

Example:

```bash
dirval ./my-folder --validate
```

Exit codes:

* `0` → directory matches the stored stamp
* `1` → files, subdirectories or links were added, removed or renamed
* `3` → directory or stamp file not found, or the stamp file holds no stamp
* `4` → a file or a subdirectory cannot be read
* `5` → all names match, but the content of a file or the target of a link has changed

## 📖 How It Works

* The tool recursively walks through the given directory and collects all file and subdirectory paths.
* The stamp file (`directory_stemp.json`) in the directory root is ignored automatically.
* All collected relative paths are sorted deterministically.
* A cumulative SHA-256 hash is generated from those paths.
* `hash`, `names_hash` and a timestamp are stored in `directory_stemp.json`. `names_hash` is the stricter hash of the names; `hash` keeps the stamp readable for earlier versions.
* `--stamp-content` adds `content_hash`, which covers every path together with the content of the file or the target of the link.
* During validation, `hash` is recalculated and compared first, then `names_hash` and `content_hash` if the stamp has them. A stamp of an earlier version stays valid.

## 🧑‍💻 Author

Developed by **Kevin Veen-Birkenbach**  
- 🌐 [veen.world](https://www.veen.world)

## 📜 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

## 🤝 Contributions

Contributions are welcome! Feel free to fork the repository, submit pull requests, or open issues if you have suggestions or encounter any problems. Let's improve directory validation together! 😊
