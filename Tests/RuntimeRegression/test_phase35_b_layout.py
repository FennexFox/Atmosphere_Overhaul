"""B04-B06 evidence partial ownership, not runtime or numerical approval."""
from pathlib import Path
import re
import unittest

SOURCE = Path(__file__).resolve().parents[2] / '1.6/Source/AtmosphereOverhaul'


class Phase35BEvidenceLayoutTests(unittest.TestCase):
    def test_evidence_has_one_owner(self):
        filename = 'LocalAtmosphereEngine.AffineEvidence.cs'
        target = SOURCE / 'Regression/PhaseB' / filename
        self.assertEqual(list(SOURCE.rglob(filename)), [target])
        original = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        evidence = target.read_text(encoding='utf-8-sig')
        for name in ('B04Path', 'B04Header', 'B04Vector', 'B04FieldArray', 'B04DoubleArray', 'B04IntArray', 'B04Number', 'B04Selected', 'B04WriteEnvelopeSnapshot', 'B05EpochDigest', 'B05EpochField', 'B05EpochAudit', 'B04WriteRecord', 'B04CaptureQueuedTransport'):
            declaration = r'^\s*(?:private|internal)\s+(?:static\s+)?[\w<>]+\s+' + name + r'\s*\('
            self.assertEqual(len(re.findall(declaration, evidence, re.M)), 1, name)
            self.assertFalse(re.search(declaration, original, re.M), name)
        self.assertIn('SolveAffineNativeCore(', original)
        self.assertNotIn('SolveAffineNativeCore(', evidence)

    def test_affine_request_policy_has_one_owner(self):
        filename = 'LocalAtmosphereEngine.AffineAdmission.cs'
        target = SOURCE / 'Regression/PhaseB' / filename
        self.assertEqual(list(SOURCE.rglob(filename)), [target])
        policy = target.read_text(encoding='utf-8-sig')
        adapters = [(SOURCE / 'Simulation' / name).read_text(encoding='utf-8-sig')
                    for name in ('LocalAtmosphereEngine.B04Affine.cs',
                                 'LocalAtmosphereEngine.B05Affine.cs')]
        for name in ('B04Validate', 'B06ValidateVentRequest', 'B05Validate',
                     'B04Root', 'B04Field'):
            declaration = r'^\s*private\s+(?:static\s+)?[\w<>]+\s+' + name + r'\s*\('
            self.assertEqual(len(re.findall(declaration, policy, re.M)), 1, name)
            self.assertFalse(any(re.search(declaration, a, re.M) for a in adapters), name)
        for name in ('B04Requested', 'B05Requested', 'B08R01Trial',
                     'B08R01TransportTrial'):
            declaration = r'^\s*private\s+(?:static\s+|const\s+)?[\w<>]+\s+' + name + r'\s*(?:=>|=)'
            self.assertEqual(len(re.findall(declaration, policy, re.M)), 1, name)
            self.assertFalse(any(re.search(declaration, a, re.M) for a in adapters), name)
        self.assertNotIn('SolveAffineNativeCore(', policy)
        self.assertNotIn('private DuctNetwork b04PendingNetwork', policy)
        self.assertIn('private DuctNetwork b04PendingNetwork', adapters[0])

    def test_b05_policy_precedes_publication(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        policy = (SOURCE / 'Regression/PhaseB/AffineRegressionSolvePolicy.cs').read_text(encoding='utf-8-sig')
        self.assertEqual(adapter.count('AffineRegressionSolvePolicy.ForValidatedScope('), 1)
        self.assertLess(adapter.index('B05Validate(iterations,settings,mode)'), adapter.index('AffineRegressionSolvePolicy.ForValidatedScope('))
        self.assertLess(adapter.index('"fault ordinal"'), adapter.index('AffineRegressionSolvePolicy.ForValidatedScope('))
        self.assertLess(adapter.index('B08WriteInitialAdmission('), adapter.index('input.FlowLimitQ=solvePolicy.ScratchLimitQ;'))
        # Follow the explicit policy into the shared Record boundary. Merely
        # finding a policy reference before a write is not sufficient.
        construct = 'new AffineDynamicSolve.RecordPolicy(recordLimit,!admissionWitness && (!boundary || solvePolicy.CanRecord))'
        guard = 'B04Need(!admissionWitness && (!boundary || solvePolicy.CanRecord)'
        call = 'PublishAffineRecord(net,result,exact,recordPolicy,B06ImmediateRequested?7:iterations,publishRates,ref recordStarted);'
        ordered = ('AffineRegressionSolvePolicy.ForValidatedScope(', construct, guard, call)
        pos = [adapter.index(s) for s in ordered]
        self.assertEqual(pos, sorted(pos))
        self.assertEqual(adapter.count('PublishAffineRecord('), 1)
        self.assertNotIn('recordStarted=true;', adapter)
        bridge = (SOURCE / 'Simulation/LocalAtmosphereEngine.DuctPreparation.cs').read_text(encoding='utf-8-sig')
        publish = bridge.split('private void PublishAffineRecord(', 1)[1].split('private void MarkDynamicRecorded(', 1)[0]
        ordered = ('RequireDynamicPreparation(net);', 'policy.RequirePublish(exact,net.FPerQ);',
                   'recordStarted=true;', 'publishBoundaryRates?.Invoke();',
                   'Array.Copy(final.Pressure,', 'DuctsEndSolve(Pressure.Read);', 'MarkDynamicRecorded(net);')
        pos = [publish.index(s) for s in ordered]
        self.assertEqual(pos, sorted(pos))
        common = (SOURCE / 'Simulation/AffineDynamicSolve.cs').read_text(encoding='utf-8-sig')
        require = common.split('internal void RequirePublish(', 1)[1].split('private static void Need(', 1)[0]
        self.assertLess(require.index('Need(canPublish,'), require.index('RequireLimit(exact,fPerQ);'))
        self.assertIn('CanRecord => StopStage==AffineRegressionStopStage.ConditionalRecord', policy)
        self.assertNotIn('GuardedPortRequest(', policy)

    def test_b05_policy_receipts_use_same_value(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        evidence = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.AffineEvidence.cs').read_text(encoding='utf-8-sig')
        admission = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.AffineAdmission.cs').read_text(encoding='utf-8-sig')
        for name in ('B05ActiveRecordLimitQ', 'B08DetachedFlowLimitQ'):
            self.assertNotIn(name, adapter + evidence + admission)
        self.assertNotIn('B05 validated policy mismatch', adapter)
        self.assertIn('B08WriteInitialAdmission(run.Ordinal,serial,net,response,input,initialFlow,solvePolicy,dt)', adapter)
        self.assertIn('B08WriteDetachedTerminal(run.Ordinal,serial,net,response,result,exact,solvePolicy,dt)', adapter)
        self.assertIn('jetRates,epochAudit,solvePolicy); published=true;', adapter)
        self.assertEqual(evidence.count('B04Number(b,"recordLimitQ",solvePolicy.RecordLimitQ)'), 3)
        self.assertIn('f.FlowLimitQ==solvePolicy.ScratchLimitQ', evidence)
        self.assertIn('if(solvePolicy.CanRecord)', evidence)
        self.assertIn('if(solvePolicy.CheckInitialCoarse)', evidence)
        self.assertIn('if(solvePolicy.HighSeedTracer)', evidence)

    def test_common_live_operator_bridge(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        bridge = (SOURCE / 'Simulation/LocalAtmosphereEngine.AffineOperator.cs').read_text(encoding='utf-8-sig')
        for token in ('B04', 'B05', 'B06', 'GuardedPortRequest(', 'session.', 'File.'):
            self.assertNotIn(token, bridge)
        for token in ('BuildPreparedAffineInput(', 'AdvancePreparedAffineEpoch(', 'RequirePreparedAffineTerminal('):
            self.assertEqual(adapter.count(token), 1)
        ordered = ('BuildPreparedAffineInput(', 'AffineDynamicSolve.Run(', 'AdvancePreparedAffineEpoch(',
                   'RequirePreparedAffineTerminal(', 'recordPolicy.RequireLimit(', 'PublishAffineRecord(')
        pos = [adapter.index(token) for token in ordered]
        self.assertEqual(pos, sorted(pos))
        update = bridge.split('private float[] AdvancePreparedAffineEpoch(', 1)[1].split('private double[] RequirePreparedAffineTerminal(', 1)[0]
        ordered = ('live/scratch epoch mismatch', 'DynamicRequireUpdateState(', 'beforeChoke?.Invoke()',
                   'projectionChoke!=null || afterChoke!=null ? rows.Pressure.ToArray() : null',
                   'DynamicApplyChoke(rows.Pressure,', 'requireSupport?.Invoke()', 'afterChoke(updatePressure)', 'beforeCopy?.Invoke(',
                   'updated affine row shape', 'FaceOpenX.AsSpan().CopyTo(rows.X)', 'nextRhs.AsSpan().CopyTo(rows.Rhs)')
        pos = [update.index(token) for token in ordered]
        self.assertEqual(pos, sorted(pos))
        self.assertNotIn('DynamicApplyChoke(', adapter)
        self.assertNotIn('DuctsEndSolve(', bridge)
        self.assertNotIn('MarkDynamicRecorded(', bridge)

    def test_prepared_passive_candidate_kernel(self):
        adapter = (SOURCE / 'Simulation/LocalAtmosphereEngine.B04Affine.cs').read_text(encoding='utf-8-sig')
        passive = (SOURCE / 'Simulation/LocalAtmosphereEngine.PassiveAffine.cs').read_text(encoding='utf-8-sig')
        core = (SOURCE / 'Simulation/AffineDynamicSolve.cs').read_text(encoding='utf-8-sig')
        # Historical names of pure source-law and checkpoint helpers are allowed;
        # no B05 protocol/fixture admission is allowed on the independent path.
        independent = passive
        for helper in ('B05CaptureRealJetIdentity','B05JetRates','B05JetSourceRhs','B05JetLaw','B05RateDefectLimit', 'B05 numerical'):
            independent = independent.replace(helper, '')
        for token in ('B04', 'B05', 'B06', 'GuardedPortRequest(', 'session.', 'File.', 'DuctsEndSolve('):
            self.assertNotIn(token, independent)
        self.assertNotIn('PublishAffineRecord(', passive.split('private LocalAtmosphereSolverPath SolvePreparedPassiveTransaction(', 1)[0])
        ordered = ('B05Validate(iterations,settings,mode)', 'AffineRegressionSolvePolicy.ForValidatedScope(',
                   'bool passiveCandidate=', 'groups=BuildPreparedPassiveGroups(', 'result=RunPreparedPassiveAffine(',
                   'RequirePreparedAffineTerminal(', 'recordPolicy.RequireLimit(', 'PublishAffineRecord(', 'b10-passive-kernel.csv')
        positions = [adapter.index(token) for token in ordered]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('result=AffineDynamicSolve.Run(', adapter)
        self.assertIn('ClassifyAtmosphericSupports(', passive)
        self.assertIn('AffineDynamicSolve.BuildJointAggregateBasis(', passive)
        self.assertIn('RequireDynamicPreparation(net);', passive)
        self.assertIn('AdvancePreparedAffineRows(rows,beta,rhs,effectiveRhs', passive)
        self.assertIn('bounded && !captureWindows && beforeCopy==null', passive)
        self.assertIn('detached=u=>Advance(u.Rows,u)', passive)
        self.assertIn('scoped=rows=>Advance(rows,null)', passive)
        self.assertIn('sourceRhs,snapshot,beforeCopy,support);', passive)
        entry = core.split('internal static Result RunPassiveCandidate(', 1)[1].split('internal static Result Run(', 1)[0]
        self.assertIn('requirePassive:true', entry)
        run = core.split('internal static Result Run(', 1)[1]
        # GeneralDuct passes an explicit disconnected-layout authority through the
        # same passive check. Keep the historical before-kernel ordering and
        # require the new opt-in to be screened before the layout can be used.
        self.assertIn('allowDisconnected:allowDisconnected', entry)
        entry_guard = 'Need(!allowDisconnected || (interiorMic && skyComponents==null && !allowOpenBlock && !allowJetBlock)'
        self.assertLess(entry.index(entry_guard), entry.index('return Run('))
        run_guard = 'Need(!allowDisconnected || (interiorMic && requirePassive && skyComponents==null)'
        validate = 'if(requirePassive) RequirePassiveLayout(snapshot,layout,skyComponents,allowDisconnected);'
        self.assertLess(run.index(run_guard), run.index(validate))
        self.assertLess(run.index(validate), run.index('DynamicGuardedSolve.RunAffine('))
        layout = core.split('private static void RequirePassiveLayout(', 1)[1].split('internal static Result RunPassiveCandidate(', 1)[0]
        self.assertIn('if(!allowDisconnected) foreach(int c in response.Components) Need(c>=0', layout)
        self.assertIn('allowDisconnected:RequireAffineDispatch()?.MapOwner==AffineCycleAdmission.MapKind.GeneralDuct', passive)
        self.assertNotIn('detachedHighSeed:', entry)
        self.assertNotIn('initializeCoarse:', entry)
        self.assertIn('seedPolicy:seedPolicy', entry)
        dynamic = (SOURCE / 'Simulation/DynamicGuardedSolve.cs').read_text(encoding='utf-8-sig')
        self.assertLess(dynamic.index('RequireAffineResourceBudget(source);'), dynamic.index('initializeCoarse=SelectInitialCoarse('))
        selector = dynamic.split('internal static bool SelectInitialCoarse(', 1)[1].split('private static Result RunCore(', 1)[0]
        self.assertIn('RequireAffineSeed(source,true', selector)
        self.assertIn('SeedDisposition.Working)return false', selector)
        self.assertNotIn('ordinal', selector)

    def test_open_boundary_complete_support(self):
        passive = (SOURCE / 'Simulation/LocalAtmosphereEngine.PassiveAffine.cs').read_text(encoding='utf-8-sig')
        block = passive.split('private int[] PreparedOpenBoundaryBlock(', 1)[1].split('private void RequirePreparedCandidateFan(', 1)[0]
        for token in ('PreparedPassiveSkyComponents(net,true)', 'net.GrilleIsOpen(g)', 'enclosureOf[c]==id',
                      '!IsSealedComponent(component)', 'Array.IndexOf(group,c)<0', 'GuardedPortBlock.MaxBlockCells',
                      'cells.Count+1==enclosureCount[id]', 'crossing'):
            self.assertIn(token, block)
        tx = passive.split('private LocalAtmosphereSolverPath SolvePreparedPassiveTransaction(', 1)[1]
        self.assertIn('skip=="no_eligible_closed_duct_component"', tx)
        self.assertIn('groups,extraBlock,', tx)
        self.assertIn('corrections==(groups==null?0:3)', tx)
        self.assertIn('PreparedOpenBoundaryBlock(net,input.CoarseGroups)', passive)
        self.assertIn('allowOpenBlock:jets==null && input.AdditionalBlockCells!=null', passive)

    def test_independent_jet_source_contract(self):
        passive = (SOURCE / 'Simulation/LocalAtmosphereEngine.PassiveAffine.cs').read_text(encoding='utf-8-sig')
        tx = passive.split('private LocalAtmosphereSolverPath SolvePreparedPassiveTransaction(', 1)[1]
        for token in ('PreparedJetBlock(net,jets,groups)', 'B05CaptureRealJetIdentity(immutable,pressureBefore,jets)',
                      'input.Rhs=sourceRhs(Pressure.Read)', 'rateProposals==7', 'B05RateDefectLimit',
                      'RequirePreparedAffineTerminal(net,result,serial,pressureBefore,beta,effectiveRhs)',
                      'int recordSweeps=iterations;', 'immediateTrace==null || (!dispatch.ObserveRegression',
                      'immediateR01 ? basis!=null && groups!=null && net.Grilles.Length==2 && !dispatch.SkyCandidate',
                      '!dispatch.FanCandidate && jets==null :', 'passiveNoDuctBasis && groups==null',
                      'immediateR01 && immediateTrace.Completed>0 ? GuardedPortBlock.SeedPolicy.WorkingOnly',
                      '!dispatch.FanCandidate && jets==null',
                      'PublishAffineRecord(net,result,exact,recordPolicy,recordSweeps,publishRates,ref recordStarted)'):
            self.assertIn(token, tx)
        self.assertLess(tx.index('rateProposals==7'), tx.index('publishRates=()=>'))
        self.assertLess(tx.index('publishRates=()=>'), tx.index('PublishAffineRecord('))
        self.assertIn('PreparedJetBlock(net,jets,input.CoarseGroups)', passive)
        self.assertIn('cells.Count+2<=GuardedPortBlock.MaxBlockCells', passive)

    def test_independent_passive_transaction(self):
        passive = (SOURCE / 'Simulation/LocalAtmosphereEngine.PassiveAffine.cs').read_text(encoding='utf-8-sig')
        tx = passive.split('private LocalAtmosphereSolverPath SolvePreparedPassiveTransaction(', 1)[1]
        ordered = ('authority();', 'CaptureAffinePressureCheckpoint(', 'AcquireDynamicPreparation(',
                   'BuildCoupledCoarseSystem(', 'BuildPreparedPassiveGroups(', 'RunPreparedPassiveAffine(',
                   'RequirePreparedAffineTerminal(', 'PublishAffineRecord(', 'observeRecord?.Invoke(')
        pos = [tx.index(token) for token in ordered]
        self.assertEqual(pos, sorted(pos))
        independent = tx
        for helper in ('B05CaptureRealJetIdentity','B05JetRates','B05JetSourceRhs','B05JetLaw','B05RateDefectLimit', 'B05 numerical'):
            independent = independent.replace(helper, '')
        for token in ('B04', 'B05', 'B06', 'GuardedPortRequest(', 'session.', 'File.', 'SolveLegacyCompressibleIterations('):
            self.assertNotIn(token, independent)
        for token in ('coefficientsBefore?.Restore()', 'pressureBefore?.Restore()', 'AbandonDynamicPreparation()'):
            self.assertIn(token, tx)
        dispatch = (SOURCE / 'Simulation/LocalAtmosphereEngine.Compressible.cs').read_text(encoding='utf-8-sig')
        self.assertLess(dispatch.index('affineDispatch.IndependentPassive'), dispatch.index('solverPath = SolveAffineNative('))
        self.assertIn(': SolvePreparedPassiveTransaction(affineDispatch,', dispatch)
        witness = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.PassiveAffineWitness.cs').read_text(encoding='utf-8-sig')
        self.assertLess(witness.index('B05Validate('), witness.index('SolvePreparedPassiveTransaction('))
        self.assertLess(witness.index('SolvePreparedPassiveTransaction('), witness.index('B04WriteRecord('))
        self.assertIn('b10-independent-passive.csv', witness)

    def test_direct_reference_and_no_coarse_boundary(self):
        passive = (SOURCE / 'Simulation/LocalAtmosphereEngine.PassiveAffine.cs').read_text(encoding='utf-8-sig')
        observer = (SOURCE / 'Regression/PhaseB/LocalAtmosphereEngine.DirectAffineReference.cs').read_text(encoding='utf-8-sig')
        reg = (SOURCE / 'RimWorld/AtmosphereMapComponent.Regression.cs').read_text(encoding='utf-8-sig')
        self.assertIn('basis==null && skip=="no_eligible_closed_duct_component"', passive)
        self.assertIn('&& dispatch.SeedPolicy==GuardedPortBlock.SeedPolicy.WorkingOnly;', passive)
        self.assertIn('allowNoCoarse:allowNoCoarse', passive)
        self.assertIn('if(trace==null || !trace.DirectReference || trace.SpeedStart != 0)return null;', observer)
        self.assertIn('if (trace.DirectReference && trace.SpeedStart == 0)', reg)
        self.assertIn('trace.DirectReferenceRows=b.Append', observer)
        self.assertNotIn('File.', observer)
        self.assertNotIn('GuardedPortRequest(', observer)
        self.assertIn('DirectReference = r.DirectAffine', reg)
        self.assertIn('"b10-direct-terminal-"', reg)
        finish = reg[reg.index("private void FinishRegression("):]
        render = finish.index("reference.Fields.Render(reference.Tail)")
        self.assertLess(finish.index('Path.Combine(r.Directory, "failure.txt")'), render)
        self.assertLess(render, finish.index('File.Move(tmp, Path.Combine(r.Directory, "run.json"))'))
        self.assertIn("b10DeferredTerminalCount", finish)

    def test_reusable_cores_stay_in_simulation(self):
        for filename in ('AffineDynamicSolve', 'AffinePortLayout', 'GuardedPortBlock',
                         'DynamicOperatorEpoch', 'DynamicStateCheckpoint', 'DuctPreparationIdentity'):
            self.assertTrue((SOURCE / 'Simulation' / (filename + '.cs')).is_file(), filename)


if __name__ == '__main__':
    unittest.main()
