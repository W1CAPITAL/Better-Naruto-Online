"""MapInfo.map reader matching map.data.MapData and base.MapGridUtil.

The downloaded map stores walkable isometric cells, not screen rectangles.
Coordinates in ProtoPlayerMoveRequest are map pixels.
"""
import math
from pathlib import Path
import struct


class NavigationMap:
    def __init__(self, path):
        data = Path(path).read_bytes()
        if not 24 <= len(data) <= 64 * 1024 * 1024:
            raise ValueError('Comprimento de MapInfo.map inválido.')
        (self.width, self.height, _, _, self.columns, self.rows,
         self.tile_width, self.tile_height) = struct.unpack_from('>4i4h', data)
        if not (0 < self.width <= 65536 and 0 < self.height <= 65536
                and 0 < self.columns <= 4096 and 0 < self.rows <= 4096
                and self.columns * self.rows <= 4_000_000
                and 0 < self.tile_width <= 4096 and 0 < self.tile_height <= 4096):
            raise ValueError('Dimensões de MapInfo.map inválidas.')
        self.walkable = set()
        position = 24
        while position < len(data):
            if len(data) - position < 17:
                raise ValueError('Célula de MapInfo.map truncada.')
            x, y, sign, _, _ = struct.unpack_from('>iiBii', data, position)
            position += 17
            if sign:
                if len(data) - position < 4:
                    raise ValueError('Bloco de MapInfo.map truncado.')
                position += 4
            if not (0 <= x < self.columns and 0 <= y < self.rows) or (x, y) in self.walkable:
                raise ValueError('Célula de MapInfo.map fora da grade ou duplicada.')
            self.walkable.add((x, y))

    def grid(self, point):
        x, y = point
        if not (type(x) is int and type(y) is int
                and 0 <= x < self.width and 0 <= y < self.height):
            raise ValueError('Coordenada de movimento fora do mapa.')
        # Algebraic form of MapGridUtil.getTilePoint for nonnegative pixels.
        return (x / self.tile_width + y / self.tile_height,
                (self.width - x) / self.tile_width + y / self.tile_height)

    def landing(self, preferred, objective, hazards):
        """Find an approach on the same connected floor as the objective."""
        def distance(point,other):
            return (point[0]-other[0])**2+(point[1]-other[1])**2
        def center(cell):
            a,b=cell
            return (round((self.width+(a-b)*self.tile_width)/2),
                    round((a+b+1-self.width/self.tile_width)*self.tile_height/2))
        def valid(cell):
            x,y=center(cell)
            return 0<=x<self.width and 0<=y<self.height
        floor=filter(valid,self.walkable)
        start=min(floor,key=lambda c:(distance(center(c),objective),c),default=None)
        if start is None:
            raise ValueError('Não há chão disponível na entrada desta fase.')
        todo=[start]
        seen={start}
        best=None
        for a,b in todo:
            for neighbor in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if neighbor not in seen and neighbor in self.walkable and valid(neighbor):
                    seen.add(neighbor)
                    todo.append(neighbor)
            p=center((a,b))
            # Prefer a place outside all aggro radii. If the room is tiny
            # choose the safest available tile instead of a blocked corner.
            danger=max((radius**2-distance(p,enemy) for enemy,radius in hazards),default=0)
            rank=(max(0,danger),distance(p,preferred),p)
            if best is None or rank<best:
                best=rank
        self.validate_route([best[2]])
        return best[2]

    def cells_on_segment(self, start, end):
        a, b = self.grid(start), self.grid(end)
        cell = [math.floor(a[0]), math.floor(a[1])]
        target = (math.floor(b[0]), math.floor(b[1]))
        delta = [b[i] - a[i] for i in (0, 1)]
        step = [1 if d > 0 else -1 if d < 0 else 0 for d in delta]
        crossing, increment = [], []
        for i in (0, 1):
            if step[i]:
                edge = cell[i] + (1 if step[i] > 0 else 0)
                crossing.append((edge - a[i]) / delta[i])
                increment.append(abs(1 / delta[i]))
            else:
                crossing.append(math.inf)
                increment.append(math.inf)
        for _ in range(self.columns + self.rows + 1):
            yield tuple(cell)
            if tuple(cell) == target:
                return
            first = min(crossing)
            if first >= 1 - 1e-12:
                # An endpoint on an edge belongs to floor(endpoint), even when
                # moving in the negative direction. Do not step past that edge.
                yield target
                return
            # A segment crossing an exact vertex enters the diagonal cell.
            for i in (0, 1):
                if crossing[i] <= first + 1e-12:
                    cell[i] += step[i]
                    crossing[i] += increment[i]
        raise ValueError('Segmento de movimento excede a grade do mapa.')

    def validate_route(self, points):
        if not 1 <= len(points) <= 2048:
            raise ValueError('A rota deve conter de 1 a 2048 pontos.')
        for point in points:
            cell = tuple(math.floor(value) for value in self.grid(point))
            if cell not in self.walkable:
                raise ValueError('Destino de movimento não caminhável.')
        for start, end in zip(points, points[1:]):
            cells = list(self.cells_on_segment(start, end))
            for index, (x, y) in enumerate(cells):
                if (x, y) in self.walkable:
                    continue
                if index == 0 or index + 1 == len(cells):
                    raise ValueError('Extremidade de rota inválida.')
                prev, after = cells[index-1], cells[index+1]
                # The client simplifies paths. Two successive diagonal moves
                # can graze the very corner of a solid cell. Require a valid
                # two-step path on the opposite side of that same vertex.
                other = (prev[0] + after[0] - x, prev[1] + after[1] - y)
                if (abs(prev[0]-after[0]) == abs(prev[1]-after[1]) == 1
                        and all(c in self.walkable for c in (prev, after, other))):
                    ax, ay = self.grid(start)
                    bx, by = self.grid(end)
                    vx, vy = max(prev[0],after[0]), max(prev[1],after[1])
                    distance = abs((bx-ax)*(vy-ay) - (by-ay)*(vx-ax)) / math.hypot(bx-ax,by-ay)
                    if distance <= 0.125:
                        continue
                raise ValueError('A rota atravessa uma célula não caminhável.')
