"""Build a deterministic source distribution, never a copy of a player's directory."""
from pathlib import Path
import hashlib
import zipfile

FILES = [
    "ABRIR-CLIENTE-LOCAL.cmd",
    "JOGAR-LUNA-ONLINE.cmd",
    "PREPARAR-LUNA.cmd",
    "cloudflare/schema.sql",
    "cloudflare/worker.mjs",
    "cloudflare/test-worker.mjs",
    "cloudflare/wrangler.example.jsonc",
    "offline-bootstrap/run.py",
    "offline-bootstrap/OfflineClient.cs",
    "offline-bootstrap/diagnostics.py",
    "offline-bootstrap/game_server.py",
    "offline-bootstrap/local_protocol.py",
    "offline-bootstrap/local_world.json",
    "offline-bootstrap/navigation.py",
    "offline-bootstrap/world_data.py",
    "offline-bootstrap/manage_roster.py",
    "offline-bootstrap/presence.py",
    "offline-bootstrap/resource_index.py",
    "offline-bootstrap/test_bootstrap.py",
    "offline-bootstrap/test_local_protocol.py",
    "offline-bootstrap/test_world_protocol.py",
    "offline-bootstrap/test_roster_protocol.py",
    "offline-bootstrap/test_gameplay.py",
    "offline-bootstrap/test_diagnostics.py",
    "offline-bootstrap/test_presence.py",
    "offline-bootstrap/prepare.py",
    "offline-bootstrap/test_prepare.py",
    ".gitignore",
    "README.md",
    "offline-bootstrap/accounts.py",
    "offline-bootstrap/encounters.py",
    "offline-bootstrap/test_luna.py",
    "cloudflare/accounts.mjs",
    "VERSION",
    "RELEASE.md",
    "package.py",
    "INSTALAR-LUNA.cmd",
    "install.py",
    "offline-bootstrap/benefits.py",
    "offline-bootstrap/native_fight.py",
    "offline-bootstrap/supplies.py",
    "offline-bootstrap/Login.cs",
    "offline-bootstrap/Login.xaml",
    "offline-bootstrap/login_window.py",
    "offline-bootstrap/village.py",
    "offline-bootstrap/survival.py",
    "offline-bootstrap/packs.py",
    "offline-bootstrap/equipment.py",
    "offline-bootstrap/chapter.py",
    "offline-bootstrap/clan.py",
    "offline-bootstrap/creator_dialog.py",
    "offline-bootstrap/Creator.cs",
    "offline-bootstrap/Creator.xaml",
    "offline-bootstrap/HeroArt.cs",
    "offline-bootstrap/exam.py",
    "offline-bootstrap/market.py",
    "offline-bootstrap/wild.py",
    "offline-bootstrap/pilots.py",
    "offline-bootstrap/Launcher.cs",
    "offline-bootstrap/build_launcher.py",
    "offline-bootstrap/avatars.py",
    "offline-bootstrap/ZeroFour.png",
    "offline-bootstrap/ZeroFight.png",
    "offline-bootstrap/ZeroWorld.png",
    "offline-bootstrap/zero_four.py",
    "offline-bootstrap/LunaStream.cs",
    "offline-bootstrap/live_chat.py",
    "offline-bootstrap/guild.py",
    "offline-bootstrap/test_profiles.py",
    "cloudflare/live.mjs",
    "cloudflare/guild.mjs",
    "cloudflare/guild-migration.sql",
    "offline-bootstrap/luna_menu.py",
    "LunaSetup.cs",
    "build_setup.py",
    "offline-bootstrap/battle_motion.py",
    "offline-bootstrap/festival.py",
    "offline-bootstrap/journey.py",
    "offline-bootstrap/mme_data.py",
    "offline-bootstrap/scope_rules.py",
    "offline-bootstrap/visual_packs.py",
    "offline-bootstrap/test_festival.py",
    "offline-bootstrap/ZeroOnsen.png",
    "offline-bootstrap/ZeroOnsenFight.png",
    "offline-bootstrap/ZeroOnsenWorld.png",
    "offline-bootstrap/LunaEvent820011.png",
    "offline-bootstrap/LunaEvent820012.png",
    "offline-bootstrap/LunaEvent820013.png",
    "offline-bootstrap/test_cloud.py",
    "offline-bootstrap/test_navigation.py",
    "offline-bootstrap/test_movement_socket.py"
]
BASE = Path(__file__).resolve().parent


def build():
    output = BASE / 'Luna-S1.zip'
    with zipfile.ZipFile(output, 'w') as archive:
        for name in sorted(FILES):
            source = BASE / name
            if source.resolve() != source or not source.is_file():
                raise ValueError(name)
            item = zipfile.ZipInfo('luna/' + name, date_time=(2026,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError('Falha de integridade no pacote.')
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output.name)


if __name__ == '__main__':
    build()
