def __getattr__(name):
    guide = 'https://answerdotai.github.io/fasttransform/fastcore_migration_guide.html'
    raise ImportError(f"Cannot import {name!r} from {__name__}. This module moved to fasttransform.\nMigration guide: {guide}")
