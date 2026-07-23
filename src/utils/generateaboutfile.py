r"""
Generate build-time version information for the About dialog.
"""

import datetime
import json
import os
import subprocess
from pathlib import Path


def generate_about_file(source_dir=None):
	r"""Create resources/about.json and return the generated version information."""
	source_dir = Path(source_dir) if source_dir else Path(__file__).resolve().parents[1]
	project_dir = source_dir.parent
	about_path = source_dir / 'resources' / 'about.json'

	version = None
	release_date = None

	try:
		version = subprocess.check_output(
			['git', 'describe', '--tags', '--always'],
			cwd=project_dir,
			stderr=subprocess.DEVNULL,
			text=True,
		).strip()
	except (OSError, subprocess.CalledProcessError):
		pass

	if not version and about_path.exists():
		try:
			existing_about = json.loads(about_path.read_text(encoding='utf-8'))
			version = existing_about.get('version')
			release_date = existing_about.get('release_date')
		except (OSError, json.JSONDecodeError, AttributeError):
			pass

	if not version:
		version = os.environ.get('CI_COMMIT_TAG') or os.environ.get('CI_COMMIT_SHORT_SHA') or 'Unknown'

	if not release_date:
		release_date = datetime.date.today().isoformat()

	about_data = {'version': version, 'release_date': release_date}
	about_path.write_text(json.dumps(about_data), encoding='utf-8')
	print(f'Build version: {version} ({release_date})')
	return about_data


if __name__ == '__main__':
	generate_about_file()
