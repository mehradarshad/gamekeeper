def xo_has_winner(b, x):
    return any((b[a] == b[k] == b[c] == x for a, k, c in [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]))

def start(r):
    r.state = dict(turn=r.host, board=['▫️'] * 9)

def view(r, u):
    s = r.state
    return ('🎯 ' + r.players[s['turn']], [[(s['board'][j], str(j)) for j in range(i, i + 3)] for i in (0, 3, 6)])

def move(r, u, a):
    r.turn(u)
    b = r.state['board']
    r.check(a in list('012345678') and b[int(a)] == '▫️')
    x = '❌' if u == r.ids[0] else '⭕'
    b[int(a)] = x
    won = xo_has_winner(b, x)
    if won or '▫️' not in b:
        r.finish([u] if won else [], '\n'.join((''.join(b[i:i + 3]) for i in (0, 3, 6))))
    else:
        r.next()
