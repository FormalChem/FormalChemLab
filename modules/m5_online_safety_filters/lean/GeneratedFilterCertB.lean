module

public import SafetyFilterFoundations
import all SafetyFilterFoundations
import all Batteries.Data.Except

public section
namespace FormalChemLab.M5.CertB
set_option autoImplicit false
set_option maxHeartbeats 3000000
attribute [local semireducible] Rat.add Rat.mul Rat.inv

-- Zenodo 14868077, CC-BY-4.0. Voltage literals are hundredths of a mV.
def cfg : MonitorConfig 4 :=
  ⟨⟨1000000, 1/200, ![1/4, 1/2, 1, 2], fun _ => 1/4⟩, 115, 115, 1/20, 1/100, 2000, 8000⟩
def obs (v : ℕ) : Observation := ⟨v / (100 : ℚ) + -(12906977/6000), 220⟩
def quiet (v : ℕ) : Bool :=
  decide (score cfg.deadband (obs v) = 0 ∧ cusumStep cfg.kappa 0 (obs v).residual = 0)

private theorem quietBounds (xs : List ℕ) (h : xs.all quiet = true)
    (w : Fin 4 → ℚ) (hw : ∀ j, 0 ≤ w j ∧ w j ≤ 1) :
    (∀ x ∈ (scanUpdates cfg.betting.update w ((xs.map obs).map (score cfg.deadband))).map
      cfg.betting.mix, x ≤ 1) ∧
    (∀ x ∈ replayCusum cfg.kappa ((xs.map obs).map Observation.residual), x = 0) := by
  induction xs generalizing w with
  | nil => simp [scanUpdates, replayCusum]
  | cons v vs ih =>
    rw [List.all_cons, Bool.and_eq_true] at h
    obtain ⟨hz, hc⟩ := of_decide_eq_true h.1
    let u := cfg.betting.update w 0
    have hu : ∀ j, 0 ≤ u j ∧ u j ≤ 1 := by
      intro j
      have hj : 0 ≤ cfg.betting.bet j ∧ cfg.betting.bet j < 1 / cfg.betting.mean := by
        fin_cases j <;> decide
      have hm : 0 < cfg.betting.mean := by decide
      have hb := bet_bounds (G := cfg.betting.grid) (by decide) hm hj.1 hj.2 (hw j).1
        (le_refl (0 : ℚ))
      refine ⟨hb.1, hb.2.2.trans (le_trans ?_ (hw j).2)⟩
      exact mul_le_of_le_one_right (hw j).1
        (by simpa using mul_nonpos_of_nonneg_of_nonpos hj.1 (neg_nonpos.mpr hm.le))
    have mix : cfg.betting.mix u ≤ 1 := by
      simp only [Betting.mix, dot, Fin.sum_univ_succ, Finset.univ_eq_empty, Finset.sum_empty]
      change 1/4 * u 0 + (1/4 * u 1 + (1/4 * u 2 + (1/4 * u 3 + 0))) ≤ 1
      linarith [(hu 0).2, (hu 1).2, (hu 2).2, (hu 3).2]
    obtain ⟨bw, bc⟩ := ih h.2 u hu
    simp only [List.map_cons, hz, replayCusum, scanUpdates, hc, List.forall_mem_cons]
    exact ⟨⟨mix, bw⟩, trivial, bc⟩

private theorem noAlarm (xs : List ℕ) (h : xs.all quiet = true) :
    let d := replayMonitorTrace cfg (xs.map obs)
    d.1.warning = none ∧ d.1.alarm = none ∧ d.2.warning = none ∧ d.2.alarm = none := by
  obtain ⟨bw, bc⟩ := quietBounds xs h (fun _ => 1) (fun _ => ⟨zero_le_one, le_rfl⟩)
  obtain ⟨_, _, _, _, w, a, c, d⟩ := ratBetting_and_cusum_trace_replay_sound cfg (xs.map obs)
  exact ⟨w.1.mpr (fun x hx => lt_of_le_of_lt (bw x hx) (by decide)),
         a.1.mpr (fun x hx => lt_of_le_of_lt (bw x hx) (by decide)),
         c.1.mpr (fun x hx => lt_of_eq_of_lt (bc x hx) (by decide)),
         d.1.mpr (fun x hx => lt_of_eq_of_lt (bc x hx) (by decide))⟩

def control0 : List ℕ := [215980, 215977, 215987, 215936, 215957, 215944, 215953, 215936, 215980, 215952, 215973, 216031, 216017, 216034, 216094, 216094, 216110, 216085, 216109, 216116]
private theorem control0Quiet : control0.all quiet = true := by decide +kernel
def control20 : List ℕ := [216134, 216159, 216139, 216179, 216201, 216204, 216223, 216195, 216212, 216239, 216247, 216253, 216324, 216291, 216341, 216339, 216366, 216416, 216416, 216381]
private theorem control20Quiet : control20.all quiet = true := by decide +kernel
def control40 : List ℕ := [216343, 216388, 216395, 216377, 216392, 216433, 216450, 216416, 216452, 216500, 216463, 216483, 216513, 216496, 216519, 216561, 216569, 216551, 216602, 216560]
private theorem control40Quiet : control40.all quiet = true := by decide +kernel
def control60 : List ℕ := [216608, 216650, 216650, 216694, 216669, 216702, 216740, 216757, 216795, 216802, 216807, 216829, 216817, 216839, 216817, 216892, 216937, 216972, 216992, 217027]
private theorem control60Quiet : control60.all quiet = true := by decide +kernel
def control80 : List ℕ := [217027, 217038, 217085, 217103, 217065, 217091, 217098, 217116, 217131, 217150, 217135, 217161, 217144, 217152, 217146, 217142, 217136, 217129, 217198, 217206]
private theorem control80Quiet : control80.all quiet = true := by decide +kernel
def control100 : List ℕ := [217159, 217208, 217204, 217182, 217182, 217125, 217140, 217068, 217101, 217066, 217071, 217048, 217074, 217056, 217083, 217113, 217141, 217073, 217092, 217131]
private theorem control100Quiet : control100.all quiet = true := by decide +kernel
def control120 : List ℕ := [217146, 217104, 217122, 217127, 217153, 217199, 217235, 217239, 217224, 217196, 217249, 217252, 217203, 217261, 217256, 217231, 217235, 217244, 217297, 217260]
private theorem control120Quiet : control120.all quiet = true := by decide +kernel
def control140 : List ℕ := [217298, 217357, 217344, 217345, 217363, 217387, 217352, 217377, 217346, 217385, 217399, 217407, 217432, 217452, 217460, 217463, 217424, 217474, 217491, 217495]
private theorem control140Quiet : control140.all quiet = true := by decide +kernel
def control160 : List ℕ := [217513, 217530, 217530, 217522, 217575, 217561, 217585, 217556, 217605, 217606, 217630, 217603, 217587, 217601, 217642, 217727, 217694, 217738, 217751, 217713]
private theorem control160Quiet : control160.all quiet = true := by decide +kernel
def control180 : List ℕ := [217749, 217745, 217747, 217787, 217805, 217761, 217775, 217800, 217795, 217801, 217805, 217851, 217858, 217895, 217851, 217890, 217847, 217893, 217893, 217908]
private theorem control180Quiet : control180.all quiet = true := by decide +kernel
def control200 : List ℕ := [217934, 217968, 217948, 217960, 217956, 217896, 217875, 217879, 217898, 217852, 217849, 217862, 217796, 217770, 217762, 217765, 217774, 217792, 217827, 217864]
private theorem control200Quiet : control200.all quiet = true := by decide +kernel
def control220 : List ℕ := [217928, 217949, 217972, 217975, 218005, 218014, 218022, 218031, 218025, 218050, 218036, 218045, 218061, 218044, 218096, 218067, 218071, 218091, 218088, 218122]
private theorem control220Quiet : control220.all quiet = true := by decide +kernel
def control240 : List ℕ := [218120, 218124, 218116, 218147, 218104, 218115, 218144, 218135, 218169, 218177, 218192, 218193, 218172, 218205, 218175, 218204, 218182, 218138, 218200, 218141]
private theorem control240Quiet : control240.all quiet = true := by decide +kernel
def control260 : List ℕ := [218182, 218215, 218235, 218296, 218262, 218255, 218277, 218265, 218321, 218341, 218296, 218347, 218360, 218326, 218360, 218396, 218371, 218416, 218401, 218346]
private theorem control260Quiet : control260.all quiet = true := by decide +kernel
def control280 : List ℕ := [218314, 218285, 218300, 218321, 218372, 218444, 218463, 218477, 218504, 218479, 218534, 218551, 218540, 218599, 218579, 218603, 218627, 218643, 218662, 218665]
private theorem control280Quiet : control280.all quiet = true := by decide +kernel
def control300 : List ℕ := [218678, 218695, 218691, 218674, 218704, 218707, 218737, 218806, 218746, 218721, 218730, 218696, 218714, 218766, 218772, 218786, 218797, 218859, 218796, 218769]
private theorem control300Quiet : control300.all quiet = true := by decide +kernel
def control320 : List ℕ := [218800, 218813, 218903, 218894, 218884, 218879, 218892, 218900, 218915, 218981, 218949, 218975, 218952, 218996, 218985, 219029, 219010, 219022, 219007, 219056]
private theorem control320Quiet : control320.all quiet = true := by decide +kernel
def control340 : List ℕ := [219098, 219066, 219077, 219073, 219088, 219127, 219083, 219041, 219075, 219087, 219042, 219060, 219063, 218965, 218916, 218905, 218870, 218894, 218894, 218898]
private theorem control340Quiet : control340.all quiet = true := by decide +kernel
def control360 : List ℕ := [218946, 219028, 219065, 219113, 219102, 219123, 219112, 219155, 219156, 219152, 219188, 219225, 219203, 219231, 219243, 219222, 219244, 219235, 219270, 219263]
private theorem control360Quiet : control360.all quiet = true := by decide +kernel
def control380 : List ℕ := [219276, 219280, 219285, 219322, 219319, 219345, 219331, 219344, 219327, 219356, 219357, 219377, 219353, 219370, 219387, 219362, 219405, 219400, 219370, 219400]
private theorem control380Quiet : control380.all quiet = true := by decide +kernel
def control400 : List ℕ := [219375, 219426, 219458, 219421, 219469, 219465, 219464, 219528, 219473, 219513, 219481, 219514, 219544, 219526, 219571, 219582, 219576, 219616, 219608, 219633]
private theorem control400Quiet : control400.all quiet = true := by decide +kernel
def control420 : List ℕ := [219640, 219661, 219662, 219666, 219676, 219702, 219706, 219686, 219679, 219743, 219693, 219705, 219691, 219698, 219732, 219782, 219792, 219801, 219792, 219825]
private theorem control420Quiet : control420.all quiet = true := by decide +kernel
def control440 : List ℕ := [219870, 219853, 219877, 219884, 219936, 219919, 219966, 219958, 219993, 220011, 220026, 220001, 220037, 220024, 220067, 220048, 220091, 220096, 220104, 220037]
private theorem control440Quiet : control440.all quiet = true := by decide +kernel
def control460 : List ℕ := [220079, 220092, 220082, 220136, 220125, 220163, 220190, 220182, 220142, 220164, 220171, 220190, 220180, 220223, 220229, 220279, 220263, 220292, 220298, 220294]
private theorem control460Quiet : control460.all quiet = true := by decide +kernel
def control480 : List ℕ := [220322, 220341, 220308, 220341, 220358, 220373, 220369, 220336, 220389, 220371, 220356, 220370, 220392, 220427, 220390, 220430, 220431, 220440, 220427, 220405]
private theorem control480Quiet : control480.all quiet = true := by decide +kernel
def control500 : List ℕ := [220404, 220442, 220449, 220421, 220434, 220446, 220454, 220450, 220461, 220478, 220512, 220491, 220515, 220538, 220459, 220496, 220515, 220513, 220507, 220515]
private theorem control500Quiet : control500.all quiet = true := by decide +kernel
def control520 : List ℕ := [220534, 220576, 220555, 220573, 220600, 220582, 220599, 220594, 220585, 220611, 220633, 220630, 220638, 220645, 220706, 220721, 220704, 220734, 220767, 220785]
private theorem control520Quiet : control520.all quiet = true := by decide +kernel
def control540 : List ℕ := [220802, 220818, 220769, 220736, 220694, 220662, 220653, 220679, 220703, 220713, 220744, 220802, 220881, 220947, 220982, 221040, 221044, 221016, 221030, 221081]
private theorem control540Quiet : control540.all quiet = true := by decide +kernel
def control560 : List ℕ := [221064, 221071, 221096, 221107, 221076, 221113, 221089, 221129, 221131, 221148, 221140, 221167, 221142, 221164, 221183, 221193, 221219, 221215, 221211, 221224]
private theorem control560Quiet : control560.all quiet = true := by decide +kernel
def control580 : List ℕ := [221287, 221259, 221275, 221309, 221286, 221345, 221325, 221371, 221378, 221395, 221384, 221430, 221390, 221418, 221451, 221438, 221502, 221484, 221514, 221497]
private theorem control580Quiet : control580.all quiet = true := by decide +kernel
def control600 : List ℕ := [221491, 221541, 221512, 221536, 221595, 221584, 221584, 221545, 221541, 221597, 221547, 221594, 221606, 221637, 221630, 221636, 221592, 221644, 221590, 221602]
private theorem control600Quiet : control600.all quiet = true := by decide +kernel
def control620 : List ℕ := [221623, 221639, 221638, 221639, 221652, 221669, 221588, 221548, 221542, 221508, 221518, 221526, 221565, 221583, 221635, 221719, 221764, 221772, 221807, 221866]
private theorem control620Quiet : control620.all quiet = true := by decide +kernel
def control640 : List ℕ := [221866, 221894, 221917, 221882, 221906, 221905, 221934, 221930, 221937, 221942, 221910, 221938, 221955, 221983, 221968, 221939, 221965, 222019, 221990, 222053]
private theorem control640Quiet : control640.all quiet = true := by decide +kernel
def control660 : List ℕ := [222081, 222059, 222099, 222110, 222126, 222096, 222089, 222081, 222131, 222153, 222115, 222126, 222174, 222195, 222181, 222161, 222196, 222235, 222233, 222291]
private theorem control660Quiet : control660.all quiet = true := by decide +kernel
def control680 : List ℕ := [222295, 222289, 222333, 222276, 222299, 222325, 222308, 222327, 222374, 222379, 222374, 222392, 222401, 222362, 222357, 222377, 222400, 222411, 222462, 222453]
private theorem control680Quiet : control680.all quiet = true := by decide +kernel
def control700 : List ℕ := [222408, 222436, 222465, 222456, 222504, 222571, 222531, 222568, 222564, 222582, 222628, 222637, 222662, 222631, 222685, 222697, 222692, 222715, 222765, 222736]
private theorem control700Quiet : control700.all quiet = true := by decide +kernel
def control720 : List ℕ := [222762, 222772, 222745, 222775, 222785, 222796, 222773, 222795, 222823, 222840, 222852, 222901, 222865, 222883, 222917, 222919, 222894, 222935, 222864, 222841]
private theorem control720Quiet : control720.all quiet = true := by decide +kernel
def control740 : List ℕ := [222801, 222770, 222767, 222806, 222783, 222839, 222936, 222928, 222970, 222994, 222952, 222999, 223006, 223034, 222997, 223024, 223037, 223064, 223107, 223095]
private theorem control740Quiet : control740.all quiet = true := by decide +kernel
def control760 : List ℕ := [223077, 223107, 223129, 223112, 223151, 223175, 223167, 223197, 223190, 223171, 223157, 223188, 223180, 223206, 223258, 223249, 223271, 223276, 223323, 223291]
private theorem control760Quiet : control760.all quiet = true := by decide +kernel
def control780 : List ℕ := [223306, 223284, 223317, 223319, 223283, 223314, 223341, 223305, 223358, 223370, 223382, 223423, 223422, 223383, 223422, 223442, 223430, 223494, 223488, 223505]
private theorem control780Quiet : control780.all quiet = true := by decide +kernel
def control800 : List ℕ := [223512, 223491, 223501, 223535, 223555, 223608, 223595, 223591, 223602, 223594, 223634, 223640, 223601, 223659, 223660, 223697, 223671, 223662, 223706, 223715]
private theorem control800Quiet : control800.all quiet = true := by decide +kernel
def control820 : List ℕ := [223709, 223720, 223701, 223691, 223693, 223737, 223765, 223769, 223719, 223752, 223775, 223774, 223819, 223878, 223855, 223874, 223906, 223885, 223926, 223936]
private theorem control820Quiet : control820.all quiet = true := by decide +kernel
def control840 : List ℕ := [223970, 223964, 223925, 223954, 223978, 223976, 224021, 224052, 224056, 224093, 224060, 224102, 224082, 224060, 224117, 224107, 224097, 224133, 224157, 224110]
private theorem control840Quiet : control840.all quiet = true := by decide +kernel
def control860 : List ℕ := [224143, 224160, 224157, 224156, 224165, 224189, 224172, 224238, 224215, 224220, 224252, 224249, 224297, 224336, 224339, 224355, 224339, 224346, 224395, 224426]
private theorem control860Quiet : control860.all quiet = true := by decide +kernel
def control880 : List ℕ := [224420, 224426, 224437, 224451, 224445, 224494, 224515, 224521, 224550, 224509, 224494, 224555, 224549, 224568, 224519, 224582, 224538, 224570, 224611, 224592]
private theorem control880Quiet : control880.all quiet = true := by decide +kernel
def control900 : List ℕ := [224652, 224622, 224588, 224585, 224588, 224611, 224618, 224648, 224670, 224663, 224653, 224658, 224668, 224674, 224677, 224623, 224655, 224655, 224674, 224659]
private theorem control900Quiet : control900.all quiet = true := by decide +kernel
def control920 : List ℕ := [224616, 224575, 224563, 224555, 224572, 224628, 224724, 224766, 224796, 224810, 224808, 224811, 224841, 224886, 224889, 224918, 224892, 224881, 224903, 224891]
private theorem control920Quiet : control920.all quiet = true := by decide +kernel
def control940 : List ℕ := [224928, 224905, 224928, 224949, 224973, 224962, 224989, 224992, 224975, 224972, 224999, 224998, 225005, 225046, 225075, 225052, 225120, 225100, 225105, 225111]
private theorem control940Quiet : control940.all quiet = true := by decide +kernel
def control960 : List ℕ := [225153, 225166, 225183, 225182, 225236, 225246, 225237, 225250, 225241, 225267, 225267, 225302, 225284, 225325, 225350, 225327, 225371, 225384, 225393, 225420]
private theorem control960Quiet : control960.all quiet = true := by decide +kernel
def control980 : List ℕ := [225383, 225406, 225432, 225450, 225437, 225464, 225486, 225492, 225503, 225506, 225533, 225575, 225569, 225602, 225593, 225618, 225592, 225599, 225665, 225681]
private theorem control980Quiet : control980.all quiet = true := by decide +kernel
def control1000 : List ℕ := [225661, 225686, 225687, 225705, 225723, 225743, 225763, 225747, 225772, 225715, 225717, 225750, 225741, 225745, 225756, 225710, 225783, 225809, 225749, 225744]
private theorem control1000Quiet : control1000.all quiet = true := by decide +kernel
def control1020 : List ℕ := [225801, 225858, 225819, 225873, 225915, 225904, 225964, 225950, 225982, 225933, 225943, 225952, 225952, 226001, 226026, 226001, 225994, 226043, 226063, 226077]
private theorem control1020Quiet : control1020.all quiet = true := by decide +kernel
def control1040 : List ℕ := [226066, 226005, 225987, 225939, 225909, 225891, 225892, 225893, 225893, 225904, 225923, 225939, 225994, 226087, 226121, 226133, 226174, 226159, 226178, 226160]
private theorem control1040Quiet : control1040.all quiet = true := by decide +kernel
def control1060 : List ℕ := [226166, 226189, 226181, 226206, 226222, 226185, 226206, 226244, 226228, 226230, 226246, 226279, 226234, 226256, 226274, 226247, 226320, 226332, 226340, 226341]
private theorem control1060Quiet : control1060.all quiet = true := by decide +kernel

def control := control0 ++
  control20 ++
  control40 ++
  control60 ++
  control80 ++
  control100 ++
  control120 ++
  control140 ++
  control160 ++
  control180 ++
  control200 ++
  control220 ++
  control240 ++
  control260 ++
  control280 ++
  control300 ++
  control320 ++
  control340 ++
  control360 ++
  control380 ++
  control400 ++
  control420 ++
  control440 ++
  control460 ++
  control480 ++
  control500 ++
  control520 ++
  control540 ++
  control560 ++
  control580 ++
  control600 ++
  control620 ++
  control640 ++
  control660 ++
  control680 ++
  control700 ++
  control720 ++
  control740 ++
  control760 ++
  control780 ++
  control800 ++
  control820 ++
  control840 ++
  control860 ++
  control880 ++
  control900 ++
  control920 ++
  control940 ++
  control960 ++
  control980 ++
  control1000 ++
  control1020 ++
  control1040 ++
  control1060

theorem stabilizedControlNoAlarm :
    let d := replayMonitorTrace cfg (control.map obs)
    d.1.warning = none ∧ d.1.alarm = none ∧ d.2.warning = none ∧ d.2.alarm = none := by
  apply noAlarm
  simp only [control, List.all_append, Bool.and_true, control0Quiet,
    control20Quiet,
    control40Quiet,
    control60Quiet,
    control80Quiet,
    control100Quiet,
    control120Quiet,
    control140Quiet,
    control160Quiet,
    control180Quiet,
    control200Quiet,
    control220Quiet,
    control240Quiet,
    control260Quiet,
    control280Quiet,
    control300Quiet,
    control320Quiet,
    control340Quiet,
    control360Quiet,
    control380Quiet,
    control400Quiet,
    control420Quiet,
    control440Quiet,
    control460Quiet,
    control480Quiet,
    control500Quiet,
    control520Quiet,
    control540Quiet,
    control560Quiet,
    control580Quiet,
    control600Quiet,
    control620Quiet,
    control640Quiet,
    control660Quiet,
    control680Quiet,
    control700Quiet,
    control720Quiet,
    control740Quiet,
    control760Quiet,
    control780Quiet,
    control800Quiet,
    control820Quiet,
    control840Quiet,
    control860Quiet,
    control880Quiet,
    control900Quiet,
    control920Quiet,
    control940Quiet,
    control960Quiet,
    control980Quiet,
    control1000Quiet,
    control1020Quiet,
    control1040Quiet,
    control1060Quiet]

def alarmWindow : List ℕ := [231245, 231299, 231369, 231465, 231534, 231622, 231645, 231730, 231790]

def policy : Policy := ⟨0, 1, 20, 100, 2000, 8000, false, 2, 5, 10, .emergencyCurrentShutdown⟩

def replayInput (v : ℕ) (w c : ℚ) (stuck : Bool) : RTAInput :=
  let voltage := (v : ℚ) / 100
  let slack := 2650 - voltage - 192
  let b := -500 - slack + (if policy.wealthWarn ≤ w then policy.reserve else 0)
  let u := satHalfSpace1D (-250) b (1/2) 2 2
  ⟨⟨decide (2650 ≤ voltage), decide (voltage < 2000 ∨ 2500 < voltage),
    obs v, 0, 0, stuck, w, c⟩, u.toOption.isNone, u != .ok 2, slack, u.toOption.getD 0, false⟩

def inputs (vs : List ℕ) : List RTAInput :=
  let d := replayMonitorTrace cfg (vs.map obs)
  (vs.zip (d.1.trace.zip d.2.trace)).map fun (v, w, c) => replayInput v w c false

def alarmReplay := replayMonitorTrace cfg (alarmWindow.map obs)

theorem degradingIroxBettingAlarmCertified :
    alarmReplay.1.warning = some 6 ∧ alarmReplay.1.alarm = some 8 ∧
    alarmReplay.1.trace[8]? = some (401219397/4000000) ∧
    (100 : ℚ) ≤ 401219397/4000000 ∧ alarmReplay.2.alarm = none ∧
    alarmWindow.all (fun v => decide (|(obs v).residual| ≤ 220)) = true := by decide +kernel

def shutdown (xs : List RTAInput) := runRTA policy ⟨.nominal, 0⟩ xs

def Latched (s : State) : Prop :=
  ∀ tail : List RTAInput, (runRTA policy s tail).mode = .fallback ∧
    (runRTA policy s tail).latched = true ∧ ∀ i, (stepRTA policy (runRTA policy s tail) i).action =
      .shutdown .emergencyCurrentShutdown

theorem degradingIroxFallbackLatched :
    alarmReplay.1.alarm = some 8 ∧
    (shutdown ((inputs alarmWindow).take 8)).mode = .degraded ∧
    (inputs alarmWindow).getLast?.map (primaryTrigger policy) = some (some .layer2BettingAlarm) ∧
    Latched (shutdown (inputs alarmWindow)) := by
  refine ⟨degradingIroxBettingAlarmCertified.2.1, by decide +kernel, by decide +kernel, ?_⟩
  exact fallback_is_absorbing_latch policy (by decide +kernel)

-- Offline projection on minute 812. This command was never applied to the cell.
theorem deratingFilterProjectionCertified :
    satHalfSpace1D (-250) (2479 - 2650 - 250 * 2 + 192) (1/2) 2 2 = .ok (479/250) ∧
    (∀ j : ℚ, 1/2 ≤ j → j ≤ 2 → -479 ≤ -250 * j →
        (479/250 - 2)^2 ≤ (j - 2)^2) := by
  have h : satHalfSpace1D (-250) (-479) (1/2) 2 2 = .ok (479/250) := by decide +kernel
  exact ⟨by decide +kernel, (satHalfSpace1D_sound h).2.2.2⟩

def frozen : List ℕ := [218512, 218512, 218512, 218512, 218512]

def frozenInputs : List RTAInput :=
  (inputs frozen).zipIdx.map fun (i, k) =>
    { i with stuck := decide (5 ≤ k + 1) && (frozen.take (k+1)).all (· == frozen.headD 0) }

theorem stuckSensorFaultCertified :
    frozen.length = 5 ∧ (shutdown (frozenInputs.take 4)).mode = .nominal ∧
    frozenInputs.getLast?.map (primaryTrigger policy) = some (some .stuckSensorFault) ∧
    Latched (shutdown frozenInputs) := by
  refine ⟨by decide, by decide +kernel, by decide +kernel, ?_⟩
  exact fallback_is_absorbing_latch policy (by decide +kernel)

#print axioms stabilizedControlNoAlarm
#print axioms degradingIroxBettingAlarmCertified
#print axioms degradingIroxFallbackLatched
#print axioms deratingFilterProjectionCertified
#print axioms stuckSensorFaultCertified

end FormalChemLab.M5.CertB
