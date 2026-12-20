"""Environment pass for each performance."""

from lighting import light


class dress:
    def __init__(self, s, company):
        self.s = s
        self.company = company
        self.practicals = []
        s["glow"] = {"11": 0.86, "19": 0.44, "28d": 0.98, "30b": 1.17}[s.name]
        if s.name in ("11", "28d"):
            from tavern import pub

            pub(s, company)
            if s.name == "11":
                from seating import at_table

                at_table(s, company.actors)
        if s.name == "19":
            from office import office

            office(s, company)
        if s.name == "30b":
            from river import river

            river(s, company)
        from seating import tread

        self.supports = [ob for a in company.actors.values() for ob in tread(a)]
        self.rims = light(s, company)

    def pose(self, j, frame):
        for light in self.rims:
            light.pose(frame)
        for obj in self.practicals:
            obj.pose(j, frame)
