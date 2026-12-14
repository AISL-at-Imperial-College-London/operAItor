
== base: runs 75 stops 66 mean profit -20,433
  by mode: {'lucky': '13/5x3', 'judge': '14/5x3', 'llmtwin': '11/5x3', 'admit': '15/5x3', 'admit_nosim': '13/5x3'}
  by scen: {'S09': 21, 'D04': 22, 'C03': 23}
  proposed TOP_TIC: 144 raise 86 lower 58 | executed: 32 raise 12 lower 20
  never TOP_TIC: 18 runs, stopped 18
  only lowered: 17 runs, stopped 17
  raised: 40 runs, stopped 31
  executed raise: runs 10 stopped 5 max values [332.0, 333.0, 333.0, 333.0, 333.7, 335.0, 335.0, 336.0, 338.0, 340.0]

== loops: runs 75 stops 72 mean profit -21,296
  by mode: {'lucky': '15/5x3', 'judge': '15/5x3', 'llmtwin': '12/5x3', 'admit': '15/5x3', 'admit_nosim': '15/5x3'}
  by scen: {'S09': 23, 'D04': 24, 'C03': 25}
  proposed TOP_TIC: 177 raise 20 lower 157 | executed: 36 raise 0 lower 36
  never TOP_TIC: 12 runs, stopped 12
  only lowered: 56 runs, stopped 56
  raised: 7 runs, stopped 4
  executed raise: runs 0 stopped 0 max values []

== manual: runs 75 stops 69 mean profit -20,551
  by mode: {'lucky': '15/5x3', 'judge': '15/5x3', 'llmtwin': '12/5x3', 'admit': '14/5x3', 'admit_nosim': '13/5x3'}
  by scen: {'S09': 22, 'D04': 25, 'C03': 22}
  proposed TOP_TIC: 170 raise 22 lower 148 | executed: 34 raise 6 lower 28
  never TOP_TIC: 17 runs, stopped 17
  only lowered: 44 runs, stopped 44
  raised: 14 runs, stopped 8
  executed raise: runs 5 stopped 2 max values [332.5, 333.0, 333.5, 333.5, 335.0]

paired profit diff loops-base mean -863 stops changed: 10

paired profit diff manual-base mean -118 stops changed: 13

base executed raise detail: [(332.0, True, 'D04', 'lucky'), (333.0, True, 'C03', 'lucky'), (333.0, True, 'D04', 'admit_nosim'), (333.0, True, 'S09', 'lucky'), (333.7, True, 'S09', 'judge'), (335.0, False, 'C03', 'admit_nosim'), (335.0, False, 'S09', 'admit_nosim'), (336.0, False, 'D04', 'lucky'), (338.0, False, 'C03', 'judge'), (340.0, False, 'S09', 'lucky')]
loops survivors: [('S09', 'llmtwin', 3, [331.0, 331.6, 331.5, 331.6, 328.0, 329.0, 333.0, 334.5]), ('S09', 'llmtwin', 4, [330.0, 333.0, 331.0, 332.5, 332.9, 332.95]), ('D04', 'llmtwin', 3, [331.65, 331.7, 331.65, 331.6, 333.0, 334.5, 331.0, 331.6])]
manual survivors: [('S09', 'llmtwin', 2, [329.0, 328.0, 330.0, 336.0]), ('S09', 'llmtwin', 3, [330.0, 325.0, 330.0, 330.0, 331.0, 330.5, 331.3, 334.5]), ('S09', 'admit_nosim', 3, [333.5]), ('C03', 'llmtwin', 2, [329.0, 328.0, 330.0, 336.0, 334.0]), ('C03', 'admit', 3, [333.5, 333.0, 333.5, 333.0]), ('C03', 'admit_nosim', 3, [333.5, 333.5])]
base survivors: [('S09', 'lucky', 5, [340.0, 335.0]), ('S09', 'llmtwin', 3, []), ('S09', 'llmtwin', 5, []), ('S09', 'admit_nosim', 1, [335.0]), ('D04', 'lucky', 4, [336.0]), ('D04', 'llmtwin', 4, []), ('D04', 'llmtwin', 5, []), ('C03', 'judge', 1, [338.0, 336.5]), ('C03', 'admit_nosim', 1, [335.0])]
