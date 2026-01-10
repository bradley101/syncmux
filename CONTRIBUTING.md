# Contributing to Syncmux

## Development Workflow

### Branching Strategy

```
feature/xyz → release/vX.Y.Z → master → PyPI (auto-publish)
```

1. **Feature branches**: Create branches like `feature/add-logging` for individual features
2. **Release branch**: Merge feature PRs into a release branch (e.g., `release/v0.2.0`)
3. **Master merge**: When all features for a release are complete, merge the release branch into `master`
4. **Auto-publish**: GitHub Actions automatically publishes to PyPI

### Before Merging to Master

1. **Update the version** in `syncmux/version.py`:
   ```python
   __version__ = '0.2.0'  # Bump appropriately
   ```

2. **Ensure all tests pass locally**:
   ```bash
   pip install pytest
   pytest tests/ -v
   ```

### Versioning Guidelines

- **Patch** (0.1.0 → 0.1.1): Bug fixes, minor changes
- **Minor** (0.1.0 → 0.2.0): New features, backward compatible
- **Major** (0.1.0 → 1.0.0): Breaking changes

## Setting Up PyPI Publishing (One-time setup)

1. Go to [PyPI Account Settings](https://pypi.org/manage/account/)
2. Create an API token scoped to the `syncmux` project
3. Add the token as a GitHub Secret:
   - Go to your GitHub repo → Settings → Secrets and variables → Actions
   - Click "New repository secret"
   - Name: `PYPI_API_TOKEN`
   - Value: Your token (starts with `pypi-`)
