"""Local administrator console for this module's own development database."""
import json
from world import World, WorldError, CURRENCIES, SYSTEMS, MAPS


def menu(world, read=input, out=print):
    selected=None
    def show(value): out(json.dumps(value,ensure_ascii=False,indent=2))
    while True:
        out('\nADMIN LOCAL | Personagem: '+(selected or 'nenhum'))
        out('1 Criar personagem | 2 Selecionar | 3 Moedas | 4 Velocidade\n5 Teleporte | 6 Sistemas | 7 Estado | 8 Auditoria\n9 Listar personagens | 10 Renovar token | 0 Sair')
        try:
            op=read('Opcao: ').strip()
            if op=='0': return
            if op=='1':
                player=world.create(read('Nome: ')); selected=player['id']
                show({'id':selected,'token':player['token']});out('Guarde o token para o cliente local. Ele nao sera exibido novamente.')
            elif op=='2':
                candidate=read('ID: ').strip();world.get(candidate); selected=candidate
            elif op=='9': show([{'id':p['id'],'name':p['name']} for p in world.list()])
            elif op not in {'3','4','5','6','7','8','10'}: out('Opcao invalida.')
            elif not selected: out('Crie ou selecione um personagem primeiro.')
            elif op=='3':
                currency=read('Moeda ('+', '.join(CURRENCIES)+'): ').strip().lower();value=int(read('Novo saldo: '));show(world.set_balance(selected,currency,value,read('Motivo: ')))
            elif op=='4':
                speed=float(read('Multiplicador (0.5 a 4): ').replace(',','.'));show(world.set_speed(selected,speed,read('Motivo: ')))
            elif op=='5':
                out('Mapas e limites: '+str(MAPS));name=read('Mapa: ').strip().lower();x=float(read('X: ').replace(',','.'));y=float(read('Y: ').replace(',','.'));show(world.teleport(selected,name,x,y,read('Motivo: ')))
            elif op=='6':
                system=read('Sistema ('+', '.join(SYSTEMS)+'): ').strip().lower();flag=read('Liberar? (s/n): ').strip().lower()
                if flag not in ('s','n'): raise WorldError('Use s ou n.')
                show(world.set_system(selected,system,flag=='s',read('Motivo: ')))
            elif op=='7':show(world.get(selected))
            elif op=='8':show(world.audit(selected))
            elif op=='10':show({'id':selected,'token':world.rotate_token(selected,read('Motivo: '))})
        except (EOFError,KeyboardInterrupt): return
        except ValueError as e: out('Erro: '+str(e))

if __name__=='__main__':
    try: menu(World())
    except WorldError as e: print('Erro: '+str(e));raise SystemExit(1)
