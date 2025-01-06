'''
Created on Mar 29, 2015

@author: Pete
'''
import system
from ils.common.error import catchError
from ils.config.common import getDatabase
from ils.io.util import readTag, writeTag
from ils.log import getLogger
log = getLogger(__name__)

def valueChanged(tagPath):
    import time
    
    # Find the root of the tag by stripping off the /value or /sampleTime   
    tagRoot=tagPath.rstrip('/trigger') 
        
    try:
        log.trace("Detected a value change in: %s" % (tagPath))
        
        database = readTag(tagRoot + "/Parameters.database").value 
        enabled=readTag(tagRoot + '/processingEnabled').value

        if enabled:
            # Because the value and the sampleTime tags both update nearly simultaneously, wait here 
            # to allow them to both complete and keep the data consistent
            time.sleep(5)
            from ils.labData.scanner import storeSelector
            storeSelector(tagRoot, database)
        else:
            log.trace("Skipping the value change because processing is not enabled")
    except:
        txt = catchError("%s.valueChanged" % (__name__))
        log.error(txt)
        
    # Reset the trigger
    writeTag(tagRoot + "/trigger", False)


def configureSelector(unitName, selectorName, sourceName, tagProvider, database):
    '''
    Update the expression in the selector tag to get its values from a new source
    This operates entirely on tags and has no database transactions
    '''
    parentTagPath = '[' + tagProvider + ']LabData/' + unitName + '/'
    tagPath = parentTagPath + selectorName
    log.infof("...configuring selector <%s> for source <%s>...", tagPath, sourceName)

    # Determine the type of the UDT   
    UDTType = system.tag.getAttribute(tagPath, "UDTParentType")
    log.infof("UDT Type: %s", str(UDTType))

    if UDTType == "Lab Data/Lab Selector Value":
        badValueTag='[.]../' + sourceName + '/badValue'
        rawValueTag='[.]../' + sourceName + '/rawValue'
        sampleTimeTag='[.]../' + sourceName + '/sampleTime'
        rawSampleTimeTag='[.]../' + sourceName + '/rawSampleTime'
        valueTag='[.]../' + sourceName + '/value'
        statusTag='[.]../' + sourceName + '/status'
    
        writeTag(tagPath + "/Parameters.badValueTag", badValueTag)
        writeTag(tagPath + "/Parameters.rawValueTag", rawValueTag)
        writeTag(tagPath + "/Parameters.sampleTimeTag", sampleTimeTag)
        writeTag(tagPath + "/Parameters.rawSampleTimeTag", rawSampleTimeTag)
        writeTag(tagPath + "/Parameters.valueTag", valueTag)
        writeTag(tagPath + "/Parameters.statusTag", statusTag)
        
        # Update the LtSelector table to reflect the current active source
        valueId = system.db.runScalarQuery("select valueId from LtValue where ValueName = '%s'" % (selectorName), database)
        sourceValueId = system.db.runScalarQuery("select valueId from LtValue where ValueName = '%s'" % (sourceName), database)
        system.db.runUpdateQuery("update LtSelector set sourceValueId = %i where ValueId = %i" % (sourceValueId, valueId), database)
        
    elif UDTType == "Lab Data/Lab Selector Limit SQC":
        lowerSQCLimitTag='[.]../' + sourceName + '/lowerSQCLimit'
        lowerValidityLimitTag='[.]../' + sourceName + '/lowerValidityLimit'
        standardDeviationTag='[.]../' + sourceName + '/standardDeviation'
        targetTag='[.]../' + sourceName + '/target'
        upperSQCLimitTag='[.]../' + sourceName + '/upperSQCLimit'
        upperValidityLimitTag='[.]../' + sourceName + '/upperValidityLimit'
        
        writeTag(tagPath + "/Parameters.lowerSQCLimitTag", lowerSQCLimitTag)
        writeTag(tagPath + "/Parameters.lowerValidityLimitTag", lowerValidityLimitTag)
        writeTag(tagPath + "/Parameters.standardDeviationTag", standardDeviationTag)
        writeTag(tagPath + "/Parameters.targetTag", targetTag)
        writeTag(tagPath + "/Parameters.upperSQCLimitTag", upperSQCLimitTag)
        writeTag(tagPath + "/Parameters.upperValidityLimitTag", upperValidityLimitTag)
 
    elif UDTType == "Lab Data/Lab Selector Limit Validity":
        lowerValidityLimitTag='[.]../' + sourceName + '/lowerValidityLimit'
        upperValidityLimitTag='[.]../' + sourceName + '/upperValidityLimit'
        
        writeTag(tagPath + "/Parameters.lowerValidityLimitTag", lowerValidityLimitTag)
        writeTag(tagPath + "/Parameters.upperValidityLimitTag", upperValidityLimitTag)
        
    elif UDTType == "Lab Data/Lab Selector Limit Release":
        lowerReleaseLimitTag='[.]../' + sourceName + '/lowerReleaseLimit'
        upperReleaseLimitTag='[.]../' + sourceName + '/upperReleaseLimit'
        
        writeTag(tagPath + "/Parameters.lowerReleaseLimitTag", lowerReleaseLimitTag)
        writeTag(tagPath + "/Parameters.upperReleaseLimitTag", upperReleaseLimitTag)
    
    else:
        log.error("Unsupported UDT Type: %s" % (UDTType))     

# When a selector has a new source, the tags are configured above, but we also need to update the 
# description of the selector, which shows up in the display table.  For example, they don't want to see
# Mooney lab data (which doesn't tell them where it came from), they want to see Rx1-ML or Rx2-ML
def updateSelectorDisplayTableDescription(selectorName, sourceName, database):
    SQL = "update LtValue set Description = (select description from LtValue where ValueName = '%s') "\
        " where ValueName = '%s'" % (sourceName, selectorName)
    rows = system.db.runUpdateQuery(SQL, database)
    log.trace("Updated %i rows in LtValue" % (rows))