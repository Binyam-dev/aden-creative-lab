# What a sponsored U1 would be used for

Every test publishes its raw data (photos, scale readings, slicer project files) in this repository.

| # | Test | Measure | Pass mark |
| --- | --- | --- | --- |
| 1 | Open both lesson boards in Snapmaker Orca | Parts land on T1–T4 without manual reassignment | 4 of 4 parts on the right toolhead |
| 2 | Slice and print lesson 1 at 0.2 mm | Grams per toolhead (scale) vs slicer estimate; print time; tool changes from the G-code | Scale within 10 % of slicer |
| 3 | Mark-to-letter alignment | Gap or overlap between T2 and T3 under a 10× loupe, 11 split cells | No visible gap over 0.2 mm |
| 4 | Smallest readable mark | Print one row at 14, 18, 22 and 30 mm glyph height | Report the smallest size where every mark is a separate colour |
| 5 | Layer adhesion between colours | Push-off test on 5 marks per board | Marks stay attached |
| 6 | Profiles | Publish the working Snapmaker Orca project and filament settings | Others can print it unchanged |

Out of scope until done separately: child-safety assessment and classroom use.
