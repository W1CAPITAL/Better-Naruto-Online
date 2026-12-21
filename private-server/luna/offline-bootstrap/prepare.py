"""Create an independent Luna profile once, without replacing an existing save."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from local_protocol import LocalProtocol
from run import BASE, check_installation


def create_profile(target, name, category, resources=None):
    if target.exists():
        raise FileExistsError('Já existe uma conta local. Use ABRIR-CLIENTE-LOCAL.cmd para mantê-la.')
    target.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=target.parent) as folder:
        db = Path(folder) / 'new.sqlite3'
        local = LocalProtocol(db)
        local.world_data().resources = resources
        local.register({1:category, 2:name.encode('utf-8'), 3:1})
        local.grant_supplies()
        with local.update_world() as (state,_):
            state.pop('gear',None)
            state['money']=6000
            state.setdefault('items',{}).update({'10600009':12,'10800005':3})
        local.enable_intro()
        local.preload()
        state = local.world()
        with closing(sqlite3.connect(db)) as con:
            if con.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise ValueError('Falha de integridade no novo perfil.')
        result = dict(name=local.character()[0],level=state['level'],roster=len(local.roster()),
                      mission=local.active_task(state)['id'])
        # The source and destination share a volume. No concurrent profile can be replaced.
        if os.name == 'nt':
            os.rename(db, target)
        else:
            os.link(db, target)
        return result


def main():
    parser = argparse.ArgumentParser(description='Criar um perfil local de nível 1 com personagem, itens e as missões iniciais.')
    parser.add_argument('--name', help='Nome do jogador. Se omitido, será solicitado.')
    parser.add_argument('--class-id', type=int, choices=range(1,6), default=2, help='Classe de 1 a 5. O padrão 2 usa fogo.')
    args = parser.parse_args()
    target = BASE / 'data' / 'account.sqlite3'
    if target.exists():
        print('Já existe uma conta local. Seus dados foram preservados.', file=sys.stderr)
        return 1
    if check_installation():
        return 1
    if args.name is None:
        print('Nome do jogador local',file=sys.stderr)
    try:
        name = (input() if args.name is None else args.name).strip()
        print(json.dumps(create_profile(target, name, args.class_id), ensure_ascii=False))
        return 0
    except (ValueError, OSError, sqlite3.Error, EOFError) as error:
        print(f'Perfil local não criado. {error}',file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
