"""Separate physical cost gaps, energy gaps, and infeasibility certificates."""
import math


def decompose(z_cont,z_disc,ground,z_S,E_S,feasibility_rate,*,penalty='slack',sample_below_z_disc=False):
    zq,eq=ground.get('z_Q'),ground.get('E_Q'); infeasible=ground.get('infeasible_ground_state')
    proven=ground.get('status')=='optimal' and ground.get('gap')==0
    if not proven: zq=eq=None; infeasible=None
    certificate=sample_below_z_disc and penalty=='slack'
    if certificate:
        if proven: assert infeasible and eq<z_disc, 'certificate contradicts exact ground state'
        else: infeasible=True
    if eq is not None and E_S is not None:
        assert E_S>=eq-max(1e-4,abs(eq)*1e-9), 'sample energy below exact ground state'
    gdisc=z_disc-z_cont
    gpen=zq-z_disc if proven and not infeasible else None
    gsolv=z_S-zq if gpen is not None and z_S is not None else None
    if gpen is not None and penalty=='slack':
        assert math.isclose(gpen,0,abs_tol=1e-4); gpen=0.
    if all(term is not None for term in (gdisc, gpen, gsolv)):
        assert math.isclose(gdisc+gpen+gsolv,z_S-z_cont,abs_tol=1e-4)
    return dict(z_cont=z_cont,z_disc=z_disc,z_Q=zq,z_S=z_S,E_Q=eq,E_S=E_S,G_disc=gdisc,G_pen=gpen,G_solv=gsolv,
                combined_gap=None if z_S is None else z_S-z_disc,energy_gap=None if eq is None or E_S is None else E_S-eq,
                infeasible_ground_state=infeasible,no_feasible_sample=z_S is None,feasibility_rate=feasibility_rate,
                sample_below_z_disc=sample_below_z_disc,infeasibility_certificate=certificate,certificate_cross_checked=bool(certificate and proven))
