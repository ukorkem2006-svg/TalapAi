"""Басқару командалары: init, seed, create-admin, backup, restore."""
import argparse
import getpass
import sys
from pathlib import Path

import launcher

launcher.ensure_flask()

from app import backup, create_app, db, service


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Чатбот-көмекшіні басқару")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="дерекқорды жасау және үлгі FAQ жүктеу")
    sub.add_parser("seed", help="үлгі деректегі жаңа санаттар мен FAQ-ты қосу (барына тимейді)")
    sub.add_parser("create-admin", help="әкімші қосу")
    sub.add_parser("backup", help="сақтық көшірме жасау")
    restore = sub.add_parser("restore", help="көшірмеден қалпына келтіру")
    restore.add_argument("name", help="көшірме файлының атауы")
    args = parser.parse_args(argv)

    app = create_app()
    database, backup_dir = app.config["DATABASE"], app.config["BACKUP_DIR"]
    try:
        if args.cmd == "init":
            conn = db.connect(database)
            added = db.load_seed(conn, Path(app.config["SEED_FILE"]))
            conn.close()
            print(f"Дерекқор дайын. Қосылған FAQ: {added}")
        elif args.cmd == "seed":
            conn = db.connect(database)
            added = db.sync_seed(conn, Path(app.config["SEED_FILE"]))
            conn.close()
            print(f"Жаңадан қосылған FAQ: {added}")
        elif args.cmd == "create-admin":
            username = input("Логин: ").strip()
            password = getpass.getpass("Құпия сөз (кемінде 8 таңба): ")
            conn = db.connect(database)
            service.create_admin(conn, username, password)
            conn.close()
            print("Әкімші қосылды.")
        elif args.cmd == "backup":
            print("Көшірме:", backup.create_backup(database, backup_dir))
        elif args.cmd == "restore":
            print(backup.restore_backup(database, backup_dir, args.name))
    except (service.ServiceError, backup.BackupError) as exc:
        print("Қате:", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
