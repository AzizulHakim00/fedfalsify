def diagnostic_core_intervention(
    datasets: Sequence[object],
    catalog: TermCatalog,
    *,
    seed: int,
    max_shared_terms: int = 6,
    max_operational_exceptions: int = 2,
    max_final_terms: int = 10,
    target_mse: float = 0.003,
    min_repair_score: float = 0.05,
    quarantine_anchor: bool = True,
    diagnostic_core_terms=None,
) -> SCSVELRCV11Output:
    """Run v11 effect-localized role certification.

    Selector/probe packets are never used for role discovery. Gate occupancy
    only decides whether a fold can estimate the candidate; role identity is
    determined by stable positive cross-fitted discovery effect.
    """
    start = perf_counter()
    if max_shared_terms != 6 or max_operational_exceptions != 2 or max_final_terms != 10:
        raise ValueError("v11 caps are frozen at shared=6, exceptions=2, final=10")
    if not quarantine_anchor:
        raise ValueError("v11 scientific path requires anchor quarantine")

    anchor = scsv_cert_method(
        datasets,
        catalog,
        seed=seed,
        max_terms=max_shared_terms,
        target_mse=target_mse,
        min_repair_score=min_repair_score,
        use_score_proposer=True,
    )
    anchor_set = set(anchor.selector_structure)
    bank_set = set(anchor.bank.candidate_terms)
    ordinary_anchor = _ordinary_anchor_terms(anchor, catalog)
    anchor_exceptions = _anchor_exception_terms(anchor, catalog)
    # Same discovery-only coefficient estimator in R and B.
    if diagnostic_core_terms is not None:
        ordinary_anchor = _ordered_terms(catalog, set(diagnostic_core_terms) - {"1"})
    ordinary_anchor = tuple(ordinary_anchor)
    _core_parts = partition_clients(datasets, seed=seed, validation_fraction=0.30)
    _core_packets = tuple(_packet(p.discovery, catalog, ordinary_anchor)
                          for p in _core_parts)
    core_anchor = _diagnostic_fit(
        _core_packets, ordinary_anchor, ordinary_anchor,
        candidate_id="diagnostic-discovery-core",
    )
    _core_bytes = sum(p.communication_bytes for p in _core_packets)

    grammar_exceptions = tuple(
        term
        for term in catalog.names()
        if term != "1"
        and catalog.get(term).kind == "exception"
        and catalog.get(term).source_term is not None
        and (
            term in anchor_set
            or catalog.get(term).source_term in bank_set
            or catalog.get(term).source_term in set(core_anchor.active_terms)
        )
    )
    candidates = tuple(dict.fromkeys(tuple(anchor_exceptions) + grammar_exceptions))

    diagnostics: list[V11DeviationDiagnostic] = []
    candidate_deviations: list[str] = []
    positive_terms: list[str] = []
    positive_sources: dict[str, list[str]] = {}
    source_ambiguity = False
    global_ambiguity = False
    extra_communication = int(_core_bytes)
    partitions = None

    if candidates:
        partitions = partition_clients(datasets, seed=seed, validation_fraction=0.30)
        selectors, probes = split_selector_probe(partitions, seed=seed)
        all_terms = tuple(
            dict.fromkeys(
                ("1",)
                + tuple(anchor.selector_structure)
                + tuple(anchor.bank.candidate_terms)
                + tuple(ordinary_anchor)
                + tuple(candidates)
            )
        )
        fit_packets, selector_packets, probe_packets, packet_bytes = _build_packets(
            partitions, selectors, probes, catalog, all_terms
        )
        extra_communication += int(packet_bytes)

        for term in candidates:
            metadata = catalog.get(term)
            source = metadata.source_term
            if source is None:
                continue
            was_anchor_exception = term in anchor_set
            in_bank = term in bank_set
            source_in_core = source in set(core_anchor.active_terms)
            source_in_bank = source in bank_set
            weak_ok = _weak_heredity_pass(source, core_anchor, anchor.bank.candidate_terms)
            candidate_deviations.append(term)

            if not weak_ok:
                role = V11EffectRole(
                    term=term,
                    admissible=False,
                    role_indices=(),
                    outside_indices=tuple(range(len(fit_packets))),
                    role_client_ids=(),
                    outside_client_ids=tuple(item.client_id for item in fit_packets),
                    eligible_client_ids=(),
                    client_effects=(),
                    reason="source absent from both ordinary core anchor and v6 high-recall bank",
                )
                diagnostics.append(
                    _empty_diag(
                        term=term,
                        source=source,
                        was_anchor_exception=was_anchor_exception,
                        in_bank=in_bank,
                        source_in_core=source_in_core,
                        source_in_bank=source_in_bank,
                        weak_ok=False,
                        role=role,
                        reason="SOURCE-PROVENANCE-MISSING",
                        quarantine_anchor=quarantine_anchor,
                    )
                )
                continue

            role, role_bytes = _localize_effect_role(
                partitions,
                core_anchor,
                all_terms,
                term,
                catalog,
                seed=seed,
            )
            extra_communication += int(role_bytes)
            if not role.admissible:
                diagnostics.append(
                    _empty_diag(
                        term=term,
                        source=source,
                        was_anchor_exception=was_anchor_exception,
                        in_bank=in_bank,
                        source_in_core=source_in_core,
                        source_in_bank=source_in_bank,
                        weak_ok=True,
                        role=role,
                        reason="EFFECT-ROLE-NOT-LOCALIZED",
                        quarantine_anchor=quarantine_anchor,
                    )
                )
                continue

            full, reduced, delta = _effect_pair(
                core_anchor,
                term,
                tuple(fit_packets[index] for index in role.role_indices),
                all_terms,
                catalog,
                candidate_prefix="scsv-elrc-v11-discovery",
            )
            invariant = _pair_invariant(full, reduced, term)
            ss, sf, sr, sd, selector_state = _conditional_summary(
                full, reduced, selector_packets, all_terms, role.role_indices
            )
            ps, pf, pr, pd, probe_state = _conditional_summary(
                full, reduced, probe_packets, all_terms, role.role_indices
            )
            pooled = _pooled_delta(ss, sf, sr, ps, pf, pr)
            gains, med, frac = _client_gains(
                full, reduced, selector_packets, probe_packets, all_terms, role.role_indices
            )
            sof, sor, sos = _outside_safety(
                full, reduced, selector_packets, all_terms, role.outside_indices
            )
            pof, por, pos = _outside_safety(
                full, reduced, probe_packets, all_terms, role.outside_indices
            )
            evidence_positive = _consensus_pass(pooled, med)
            positive = bool(invariant and sos and pos and evidence_positive)
            if positive:
                positive_terms.append(term)
                positive_sources.setdefault(source, []).append(term)

            reason = (
                "ACCEPTED"
                if positive
                else "PAIR-INVARIANT-FAIL"
                if not invariant
                else "OUTSIDE-NONDEGRADATION-FAIL"
                if not (sos and pos)
                else "POOLED-NOT-SUPPORTED"
                if pooled is None or pooled >= 0.0
                else "CLIENT-MEDIAN-CONTRADICTED"
                if med is None or med <= 0.0
                else "EVIDENCE-NOT-SUPPORTED"
            )
            diagnostics.append(
                V11DeviationDiagnostic(
                    term=term,
                    source_term=source,
                    was_anchor_exception=was_anchor_exception,
                    quarantined=bool(quarantine_anchor and was_anchor_exception),
                    in_response_bank=in_bank,
                    source_in_core_anchor=source_in_core,
                    source_in_bank=source_in_bank,
                    weak_heredity_passed=True,
                    role_admissible=True,
                    role_client_ids=role.role_client_ids,
                    outside_client_ids=role.outside_client_ids,
                    eligible_client_ids=role.eligible_client_ids,
                    client_effects=role.client_effects,
                    role_reason=role.reason,
                    deviation_coefficient=float(delta),
                    selector_support=int(ss),
                    selector_full_sse=sf,
                    selector_reduced_sse=sr,
                    selector_delta=sd,
                    selector_state=selector_state,
                    probe_support=int(ps),
                    probe_full_sse=pf,
                    probe_reduced_sse=pr,
                    probe_delta=pd,
                    probe_state=probe_state,
                    pooled_delta=pooled,
                    client_gains=gains,
                    client_median_gain=med,
                    client_positive_fraction=frac,
                    selector_outside_full_sse=float(sof),
                    selector_outside_reduced_sse=float(sor),
                    selector_outside_safe=bool(sos),
                    probe_outside_full_sse=float(pof),
                    probe_outside_reduced_sse=float(por),
                    probe_outside_safe=bool(pos),
                    pair_invariant=bool(invariant),
                    positive_pre_ambiguity=positive,
                    rejection_reason=reason,
                )
            )

        ambiguous_sources = {
            source for source, linked in positive_sources.items() if len(linked) > 1
        }
        source_ambiguity = bool(ambiguous_sources)
        accepted = tuple(
            term
            for term in positive_terms
            if catalog.get(term).source_term not in ambiguous_sources
        )
        if len(accepted) > max_operational_exceptions:
            global_ambiguity = True
            accepted = ()
    else:
        accepted = ()

    base_terms = set(ordinary_anchor)
    final_structure = _ordered_terms(catalog, (base_terms - {"1"}) | set(accepted))
    if len(final_structure) > max_final_terms:
        raise RuntimeError("v11 final structure exceeded frozen ten-term cap")
    if not set(ordinary_anchor).issubset(set(final_structure)):
        raise RuntimeError("v11 deleted an ordinary/core anchor term")
    if len(accepted) > max_operational_exceptions:
        raise RuntimeError("v11 accepted too many operational exceptions")

    if True:  # Diagnostic arms always refit the final support.
        if partitions is None:
            partitions = partition_clients(datasets, seed=seed, validation_fraction=0.30)
        final_candidate, refit_bytes = _refit(
            partitions,
            catalog,
            final_structure,
            include_validation=True,
            candidate_id="scsv-elrc-v11-final",
        )
        extra_communication += int(refit_bytes)
    else:
        final_candidate = anchor.candidate

    recertified_anchor = tuple(term for term in accepted if term in set(anchor_exceptions))
    removed_anchor = tuple(
        term for term in anchor_exceptions if term not in set(recertified_anchor)
    )
    provenance_only_sources = tuple(
        dict.fromkeys(
            catalog.get(term).source_term
            for term in accepted
            if catalog.get(term).source_term not in set(core_anchor.active_terms)
        )
    )
    stop_reason = (
        "SCSV-ELRC v11; "
        f"anchor={','.join(anchor.selector_structure)}; "
        f"ordinary={','.join(ordinary_anchor)}; "
        f"quarantined={','.join(anchor_exceptions)}; "
        f"bank={','.join(anchor.bank.candidate_terms)}; "
        f"candidates={','.join(candidate_deviations)}; "
        f"accepted={','.join(accepted)}; "
        f"removed_anchor={','.join(removed_anchor)}; "
        f"provenance_only_sources={','.join(provenance_only_sources)}; "
        f"source_ambiguity={int(source_ambiguity)}; "
        f"global_ambiguity={int(global_ambiguity)}; "
        f"final={','.join(final_structure)}"
    )
    return SCSVELRCV11Output(
        method="scsv-elrc-v11-full",
        candidate=final_candidate,
        anchor=anchor,
        anchor_structure=tuple(anchor.selector_structure),
        ordinary_anchor_structure=tuple(ordinary_anchor),
        quarantined_anchor_exceptions=tuple(anchor_exceptions),
        final_structure=tuple(final_structure),
        bank_terms=tuple(anchor.bank.candidate_terms),
        candidate_deviations=tuple(candidate_deviations),
        diagnostics=tuple(diagnostics),
        accepted_deviations=tuple(accepted),
        recertified_anchor_exceptions=tuple(recertified_anchor),
        removed_anchor_exceptions=tuple(removed_anchor),
        provenance_only_sources=tuple(provenance_only_sources),
        source_ambiguity=bool(source_ambiguity),
        global_ambiguity=bool(global_ambiguity),
        communication_bytes=int(anchor.communication_bytes + extra_communication),
        runtime_seconds=float(perf_counter() - start),
        stop_reason=stop_reason,
    )
