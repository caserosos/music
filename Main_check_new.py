#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

# READS GENRE FILE AND LISTS CONTENTS AND CHECKS NEW ALBUMS

# Import libraries
# # import time
import mod_chck_new

print('\n    Album_checker has started...')
music_folder = input('    Paste genre folder path and press enter. (1st level should be artist name.) \n')
print('    Link received, continuing code...\n')

df1, df2 = mod_chck_new.check_music_collection(
    music_folder
)



Genre_lib = music_folder + 'New_albums.xlsx'
df2.to_excel(Genre_lib)
#df1.to_excel('trial.xlsx')
print('\n    New_albums file written into music folder.')




'''
# Export data
writer = pd.ExcelWriter('/home/caser/Documents/110_Shared2a/New_albums.xlsx')
df1.to_excel(writer, sheet_name='Comp')
df_lastfm.to_excel(writer, sheet_name='Lastfm')
df_local.to_excel(writer, sheet_name='Local')

# Set col width
for sheetname in writer.sheets:
    writer.sheets[sheetname].set_column(3, 4, 30)
    writer.sheets[sheetname].set_column(6, 6, 30)

writer.close()
'''
print('    Code finished.')



