from database.library import MusicLibrary
db = MusicLibrary('library.db')
db.initialize()
print('Initialized DB at library.db')
