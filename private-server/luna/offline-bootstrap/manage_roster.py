"""Administre os ninjas persistentes da conta privada local."""

import argparse
from datetime import datetime, timezone
import json
import sqlite3
from pathlib import Path
import sys

from local_protocol import LocalProtocol


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, default=Path(__file__).parent / 'data/account.sqlite3',
                        help='Banco existente da conta local.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='Listar sequências, IDs e vagas na formação.')
    commands.add_parser('starter-kit', help='Entregar uma vez os equipamentos Genin e 99 unidades de cada alimento.')
    commands.add_parser('intro', help='Ativar a rota inicial sem apagar entregas ou recompensas pendentes.')
    commands.add_parser('training-kit', help='Entregar fragmentos e selos de treino uma única vez.')
    grant = commands.add_parser('grant', help='Liberar até três acompanhantes de teste; repetir preserva os existentes.')
    grant.add_argument('ninja_ids', nargs='+', type=int, help='IDs recrutáveis confirmados em NinjaInfoCFG.xml.')
    grant.add_argument('--level', type=int, default=1, help='Nível local inicial entre 1 e 200; padrão 1.')
    player_level = commands.add_parser('set-player-level', help='Alterar nível do principal e zerar XP do nível, preservando o mundo.')
    player_level.add_argument('level', type=int, help='Nível existente em NinjaLevelInfoCFG.xml.')
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error('O banco deve existir. Crie o personagem no cliente primeiro.')
    try:
        protocol = LocalProtocol(args.database)
        if not protocol.character():
            raise ValueError('O banco ainda não contém um personagem.')
        completed, failed = [], []
        if args.command == 'starter-kit':
            completed.append({'starter_kit_granted': protocol.grant_supplies()})
        elif args.command == 'intro':
            completed.append({'intro_started': protocol.enable_intro()})
        elif args.command == 'training-kit':
            completed.append({'training_kit_granted': protocol.stock_training()})
        elif args.command == 'grant':
            for ninja_id in args.ninja_ids:
                try:
                    sequence = protocol.grant_ninja(ninja_id, args.level)
                    completed.append({'ninja_id': ninja_id, 'sequence': sequence})
                except ValueError as error:
                    failed.append({'ninja_id': ninja_id, 'error': str(error)})
                    print(f'{ninja_id}: {error}', file=sys.stderr)
        elif args.command == 'set-player-level':
            state = protocol.set_player_level(args.level)
            completed.append({'player_level': state['level'], 'exp': state['exp']})
        if args.command != 'list':
            record = {'time': datetime.now(timezone.utc).isoformat(), 'completed': completed, 'failed': failed}
            with args.database.with_name('roster-admin.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(record) + '\n')
        roster = []
        owned = protocol.roster()
        slots = protocol.formation(protocol.world(), owned)['slots']
        for sequence, ninja_id, level, _ in owned:
            slot = slots.get(str(sequence))
            data = protocol.ninja_definition(ninja_id)
            roster.append({'sequence': sequence, 'ninja_id': ninja_id, 'level': level,
                           'slot': slot, 'name': protocol.character()[0] if sequence == 0 else data['name'],
                           'title': data['title'] or ''})
        print(json.dumps({'player_level': protocol.world()['level'], 'roster': roster, 'completed': completed, 'failed': failed}))
        return (2 if completed else 1) if failed else 0
    except (ValueError, OSError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
