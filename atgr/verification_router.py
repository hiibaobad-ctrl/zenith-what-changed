from copy import deepcopy


class VerificationRouter:

    STATES = {
        "PASS",
        "FAIL",
        "UNKNOWN",
    }

    COMMON_CHECKS = (
        "mathematical_validity",
        "source_integrity",
        "contextual_applicability",
        "evidential_completeness",
    )

    ROUTES = (
        "semantic",
        "structural",
        "executable",
    )

    def conjunction(self, states):

        if "FAIL" in states:
            return "FAIL"

        if "UNKNOWN" in states:
            return "UNKNOWN"

        return "PASS"

    def disjunction(self, states):

        if not states:
            return "UNKNOWN"

        if "PASS" in states:
            return "PASS"

        if "UNKNOWN" in states:
            return "UNKNOWN"

        return "FAIL"

    def evaluate(self, common, routes):

        if not isinstance(common, dict):
            raise ValueError("Common checks must be an object")

        if not isinstance(routes, dict):
            raise ValueError("Routes must be an object")

        if set(common) - set(self.COMMON_CHECKS):
            raise ValueError("Unknown common check")

        if set(routes) - set(self.ROUTES):
            raise ValueError("Unknown verification route")

        checks = {
            name: common.get(name, "UNKNOWN")
            for name in self.COMMON_CHECKS
        }

        for state in checks.values():

            if state not in self.STATES:
                raise ValueError("Invalid common check state")

        evaluated = {}

        for name in self.ROUTES:

            route = routes.get(name)

            if route is None:

                evaluated[name] = {
                    "applicable": False,
                    "status": "UNKNOWN",
                    "contradiction": False,
                }

                continue

            if not isinstance(route, dict):
                raise ValueError("Invalid route")

            applicable = route.get("applicable")

            if type(applicable) is not bool:
                raise ValueError("Invalid applicability flag")

            status = route.get("status", "UNKNOWN")

            if status not in self.STATES:
                raise ValueError("Invalid route status")

            contradiction = route.get(
                "contradiction", False
            )

            if type(contradiction) is not bool:
                raise ValueError("Invalid contradiction flag")

            evaluated[name] = {
                **deepcopy(route),
                "applicable": applicable,
                "status": status,
                "contradiction": contradiction,
            }

        active = {
            name: route
            for name, route in evaluated.items()
            if route["applicable"]
        }

        contradictions = [
            name
            for name, route in active.items()
            if route["contradiction"]
        ]

        common_state = self.conjunction(
            list(checks.values())
        )

        route_state = self.disjunction([
            route["status"]
            for route in active.values()
        ])

        final = self.conjunction([
            common_state,
            route_state,
            "FAIL" if contradictions else "PASS",
        ])

        status = {
            "PASS": "VERIFICATION_OBLIGATIONS_PASSED",
            "FAIL": "BLOCKED",
            "UNKNOWN": "INCOMPLETE",
        }[final]

        return {
            "status": status,
            "all_checks_passed": final == "PASS",
            "common_status": common_state,
            "alternative_route_status": route_state,
            "common_checks": checks,
            "routes": evaluated,
            "successful_routes": [
                name
                for name, route in active.items()
                if route["status"] == "PASS"
            ],
            "contradictory_routes": contradictions,
            "unresolved_common_checks": [
                name
                for name, state in checks.items()
                if state == "UNKNOWN"
            ],
            "verification_logic":
                "COMMON_AND_ALTERNATIVE_AND_NO_CONTRADICTION",
        }
