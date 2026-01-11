# WinRice

Windows 11 Customization Tool with preset profiles for gaming, streaming, development, and specialized workstations.

## Features

- **11 Preset Profiles**: Pre-configured settings for different use cases
- **Schema-Driven**: Add new settings via YAML schema, code is auto-generated
- **GUI & CLI**: Full Tkinter GUI or command-line interface
- **Portable**: Single executable with no installation required
- **Safe**: Creates system restore points before applying changes

## Profiles

| Profile | Use Case |
|---------|----------|
| LAN Gaming | Competitive gaming with maximum performance |
| Gaming + Streaming | Gaming while streaming to Twitch/YouTube |
| Gaming + NDI | Gaming with NDI output for multi-PC setups |
| Streaming Server | Dedicated encoding PC |
| Dev Workstation | General development environment |
| Dev + Streaming | Coding streams and tutorials |
| Dev + NDI | Development with NDI output |
| Creative | Video editing, graphics, audio production |
| PearsonVUE Test | Locked down for certification exams |
| PearsonVUE Admin | Test center administration |
| Retail POS | Point of sale terminals |

## Settings Categories

- **Power**: Power plan, hibernate, sleep/monitor timeouts, USB suspend
- **Privacy**: Telemetry, advertising ID, activity history, location
- **Gaming**: Game Mode, Game Bar, Game DVR, HAGS, mouse acceleration
- **Services**: Xbox services, Superfetch, Search indexing, Print Spooler
- **Network**: Nagle's algorithm, network throttling
- **Explorer**: File extensions, hidden files, classic context menu

## Installation

### Requirements

- Windows 10/11
- Python 3.11+ (for development)
- Administrator privileges (for applying settings)

### Development Setup

```bash
# Clone the repository
git clone https://github.com/ludoplex/WinRice.git
cd WinRice

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -e .[dev]

# Generate code from schema
python generate.py

# Run the application
python -m winrice.main
```

### Build Executable

```bash
# Install PyInstaller
pip install pyinstaller

# Build
pyinstaller winrice.spec

# Output: dist/WinRice.exe
```

## Usage

### GUI

```bash
python -m winrice.main
```

### CLI

```bash
# List available profiles
python -m winrice.main --list

# Apply a profile
python -m winrice.main --apply profiles/01_lan_gaming.ini

# Verbose logging
python -m winrice.main --verbose
```

## Development

### Project Structure

```
WinRice/
├── pyproject.toml          # Project configuration
├── settings_schema.yaml    # Central settings definition
├── generate.py             # Code generator
├── tasks.py                # Invoke task runner
├── templates/              # Jinja2 templates
│   ├── models.py.jinja
│   ├── widgets.py.jinja
│   └── settings.py.jinja
├── winrice/
│   ├── main.py             # Entry point
│   ├── core/
│   │   ├── models.py       # [GENERATED] Pydantic models
│   │   └── profile_manager.py
│   ├── gui/
│   │   ├── main_window.py
│   │   ├── widgets.py      # [GENERATED] Tkinter widgets
│   │   └── dialogs.py
│   ├── system/
│   │   └── settings.py     # [GENERATED] System operations
│   └── lib/
│       ├── registry.py     # Registry operations
│       └── elevation.py    # UAC helpers
└── profiles/               # Preset INI files
```

### Adding a New Setting

1. Edit `settings_schema.yaml`:

```yaml
categories:
  gaming:
    settings:
      new_setting:
        type: bool
        default: true
        description: "Description here"
        system:
          registry:
            hive: HKCU
            path: "Software\\Path\\Here"
            value: "ValueName"
            type: REG_DWORD
        gui:
          widget: checkbox
          label: "New Setting"
```

2. Regenerate code:

```bash
python generate.py
```

### Code Quality

```bash
# Lint and format
ruff check --fix .
ruff format .

# Type check
mypy winrice/

# Run all checks
invoke check
```

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run `invoke check` to ensure quality
5. Submit a pull request
