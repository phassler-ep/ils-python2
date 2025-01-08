'''
Created on Jul 9, 2014

@author: chuckc
'''


def browse(path, udtParentType):
    return []

def browseHistorical(path, udtParentType):
    return []

def configure(path, sort):
    return []

def copy(path, sort):
    return []

def deleteTags(tagPath, attributes, parameters):
    return True

def exists(tagPath):
    return True

def exportTags(tagPath, attr):
    return ""

def getConfiguration(fullTagPath, recursive):
    return ""

def importTags(tagPath):
    return ""

def move(tagPath):
    return ""

def query(tagPath):
    return ""

def queryTagCalculations(tagPath):
    return ""

def queryTagHistory(tagPath):
    return ""

def readAsync(tagPaths, callback):
    return 0.0

def readBlocking(tagPaths, timeout):
    return 0.0

def rename(tag, newName, collisionPolicy):
    pass

def requestGroupExecution(provider, tagGroup):
    pass

def writeAsync(paths, values):
    pass

def writeBlocking(tagPath, value, timeout=45000):
    pass

def writeSynchronous(tagPath, value):
    pass

def writeAllSynchronous(tagPath, value):
    pass

def writeAll(tags, vals):
    return True

def writeToTag(tagpath, vals):
    return True
