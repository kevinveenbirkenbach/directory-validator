## [1.1.4] - 2025-12-13

* Removed main.py because it's managed by the python package


## [1.1.3] - 2025-12-13

* * Update README to use PyPI-based installation and remove package-manager references


## [1.1.2] - 2025-12-13

* * Fix stable tag detection for annotated tags in PyPI publish workflow


## [1.1.1] - 2025-12-13

* * Fix PyPI publish workflow trigger to run after successful `Tests` workflow


## [1.1.0] - 2025-12-13

* *** CI / Release ***
 
* Add automated **stable-tag promotion** after successful test runs
* Introduce **PyPI publishing workflow** restricted to verified `stable` releases
* Enforce SemVer tags (`vX.Y.Z`) and use **PyPI Trusted Publishing (OIDC)**

*** Documentation ***

* Add **PyPI version** and **supported Python versions** badges
* Add **CI test status** badge
* Improve README header layout and project visibility


## [1.0.0] - 2025-12-13

* * Generate a deterministic hash representing a directory’s structure
* Create a stamp file storing the hash and creation timestamp
* Validate a directory by detecting structural changes since stamping
* Provide a simple command-line interface for stamp creation and validation

