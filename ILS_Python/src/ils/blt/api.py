'''
Created on Jul 13, 2022

@author: ils

This module provides an interface for all of the blt functions that can be called from Python.
Unless noted otherwise, all of these functions run from a client
'''

import system
from ils.config.common import getScope
from ils.common.error import catchError

import com.ils.blt.common.ApplicationRequestHandler as ApplicationRequestHandler

from ils.common.constants import GATEWAY, DESIGNER, CLIENT

from com.inductiveautomation.ignition.common.project.resource import ResourceType
from com.inductiveautomation.ignition.common.project.resource import ProjectResourceId

from ils.log import getLogger
log = getLogger(__name__)

MODULE_ID = "block"
TYPE_ID = "blt.diagram"
WATERMARK_TEXT = "Wait For New Data"

    

def clearWatermark(diagramName):
    log.tracef("In %s.clearWatermark() with %s", __name__, diagramName)
    projectResourceId = getProjectResourceId(diagramName)

    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.clearWatermark(projectResourceId)
    else:
        handler = ApplicationRequestHandler()
        handler.clearWatermark(projectResourceId)
    log.tracef("...waterMark has been cleared!")
    

def getExplanation(diagramName, blockName):
    '''
    TODO - I'd like to update this function in the gateway to take the blockName rather than the block UUID 
    to be consistent with all of the other functions. 7/15/2022
    '''
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    log.infof("In %s.getExplanation() - Getting explanation for %s on %s", __name__, blockName, diagramName)
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        explanation = handler.getExplanation(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        explanation = handler.getExplanation(projectResourceId, blockName)
    return explanation

def fetchSQCRootCause(diagramName, finalDiagnosisName):
    log.infof("In %s.fetchSQCRootCause(), looking for SQC blocks upstream of %s on %s...", __name__, finalDiagnosisName, diagramName)
    blocks = listBlocksGloballyUpstreamOf(diagramName, finalDiagnosisName)
    
    log.tracef("...found %d upstream blocks...", len(blocks))
    sqcRootCauses=[]
    for block in blocks:
        if block.getClassName() == "com.ils.block.SQC":
            blockName=block.getName()            
            blockAttributes = block.getAttributes()
            blockState = blockAttributes.get("State", None)

            log.tracef("Found: %s - %s", str(blockName), str(blockState))
            sqcRootCauses.append(block)

    return sqcRootCauses

def getBlockState(diagramName, blockName):
    log.infof("In %s.getBlockState() with block: %s, diagram: %s", __name__, blockName, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        blockState = handler.getBlockState(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        blockState = handler.getBlockState(projectResourceId, blockName)
    log.infof("...the block state is:%s", str(blockState))
    return blockState

def getBlockProperty(diagramName, blockName, propertyName):
    '''
    There are two APIs in the ControllerRequestHandler class: setBlockProperty and setBlockPropertyValue.
    The former, setBlockProperty(), does not take a value, so what in the heck is it setting???  If it doesn't take 
    a value argument then I don't have any idea what the intent is.  So I decided that the Python API is called 
    setBlockProperty() calls ControllerRequestHandler.setBlockPropertyValue().
    '''
    log.infof("In %s.setBlockProperty() with Diagram: %s, Block: %s, Property: %s", __name__, diagramName, blockName, propertyName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        propertyValue = handler.getBlockProperty(projectResourceId, blockName, propertyName)
    else:
        handler = ApplicationRequestHandler()
        propertyValue = handler.getBlockProperty(projectResourceId, blockName, propertyName)
        
    return propertyValue

def getLabValueName(diagramName, blockName):
    '''
    It sounds easy but it takes a lot of work to get the name of the lab value tag for the SQC chart.
    We start with the SQC diagnosis, because that is the entry point for SQC plotting.  The we go 
    upstream to find a labdata entry block.  Then from that we need to extract the name of the tag
    bound to the value tag path property.  We do some work to strip things off to end up with the 
    lab data name.
    '''
    
    unitName=None
    labValueName=None
    
    log.infof("In %s.getLabValueName() - Getting Lab value name for block named: <%s> on diagram: <%s>", __name__, blockName, diagramName)

    ''' Get all of the upstream blocks '''
    blocks = listBlocksGloballyUpstreamOf(diagramName, blockName)
    log.tracef("Found blocks: %s", str(blocks))

    for block in blocks:
        if block.getClassName() == "com.ils.block.LabData":
            blockName=block.getName()
            
            log.tracef("...found the LabData block named: %s", blockName)

            ''' 
            Every block has a dictionary of attributes.  A Lab Data Entry block has two propeties from which we 
            can get the name that we are after: currentValueSubscription and currentTimeSubscription.  I'll use the 
            currentValueSubscription.  From it I can get the Unit Name and the Value Name just by parsing it.
            '''
            blockAttrs = block.getAttributes()
            print "Block Attributes: ", blockAttrs
            valueTagPath = blockAttrs.get("CurrentValueSubscription", None)

            ''' Strip off the trailing /value  '''
            if valueTagPath.endswith("/value"):
                valueTagPath=valueTagPath[:len(valueTagPath) - 6]
            else:
                log.warn("Unexpected lab value tag path - expected path to end with /value")
            
            ''' Now strip off everything (provider and path from the left up to the last "/"  '''
            valueTagPath=valueTagPath[valueTagPath.find("]")+1:]
            unitName=valueTagPath[valueTagPath.find("/")+1:valueTagPath.rfind("/")]
            labValueName=valueTagPath[valueTagPath.rfind("/")+1:]
    
    log.tracef("   Found unit: <%s> - lab value: <%s>", unitName, labValueName)
    return unitName, labValueName

def listBlocksGloballyUpstreamOf(diagramName, blockName):
    log.infof("In %s.listBlocksGloballyUpstreamOf() with %s on %s", __name__, blockName, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        blocks=handler.listBlocksGloballyUpstreamOf(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        blocks=handler.listBlocksGloballyUpstreamOf(projectResourceId, blockName)
    log.tracef("...found %d blocks!", len(blocks))
    return blocks

def listBlocksGloballyDownstreamOf(diagramName, blockName):
    log.infof("In %s.listBlocksGloballyUpstreamOf() with %s on %s", __name__, blockName, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        blocks=handler.listBlocksGloballyDownstreamOf(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        blocks=handler.listBlocksGloballyDownstreamOf(projectResourceId, blockName)
    log.tracef("...found %d blocks!", len(blocks))
    return blocks

def listBlocksOnDiagram(diagramName):
    log.infof("In %s.listBlocksOnDiagram() on %s", __name__, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        blocks=handler.listBlocksInDiagram(projectResourceId)
    else:
        handler = ApplicationRequestHandler()
        blocks=handler.listBlocksInDiagram(projectResourceId)
    log.tracef("...found %d blocks!", len(blocks))
    return blocks

def propagateBlockState(diagramName, blockName):
    log.infof("In %s.propagateBlockState() with %s", __name__, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.propagateBlockState(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        handler.propagateBlockState(projectResourceId, blockName)


def resetApplicationsForUnit(unit, database):
    '''
    Reset all of the applications for a unit - this is called for a grade change.  There is
    a less severe resetApplication in the setpointSpreadsheet module for resetting a diagram 
    after a download. 
    I'm not sure how generic this is, but it followed the pattern of RESET_FD-GDA.
    The idea here is to:
        Fetch all of the diagnostic applications for a unit
            Fetch all of the diagnostic diagrams for each application
                Fetch of of the blocks on each diagram
    '''
    
    log.info("Resetting applications for unit: %s" % (unit)) 

    # Fetch all of the diagrams for all of the applications for a unit.
    SQL = "select D.DiagramName "\
        " from TkUnit U, DtApplication A, DtFamily F, DtDiagram D"\
        " where U.UnitId = A.UnitId "\
        " and A.ApplicationId = F.ApplicationId "\
        " and F.FamilyId = D.FamilyId"\
        " and U.UnitName = '%s'" % (unit)
    pds = system.db.runQuery(SQL, database)
    log.infof("Fetched %d diagrams", len(pds))
    
    ''' Find all of the blocks on all of the diagrams associated with the unit '''

    blocks=[]
    for record in pds:
        diagramName = record['DiagramName']
        log.infof("Fetching blocks for %s", diagramName)

        tBlocks = listBlocksOnDiagram(diagramName)       
        for block in tBlocks:
            if block not in blocks:
                blocks.append(block)

    log.infof("...there are %d unique blocks to consider...", len(blocks))

    # We now have a list of all blocks, now look through the list for SQC Diagnosis and Trend Diagnosis blocks and 
    # collect the blocks downstream of them.
    log.info("...resetting SQC diagnosis and trend diagnosis blocks")
    downstreamBlocks=[]
    for block in blocks:
        blockName=block.getName()
        blockClass=stripPrefix(block.getClassName())
        diagramName=block.getAttributes().get("parent")  # The parent of a block is the diagram it is on
        log.tracef("    Found a %s - %s ", blockName, blockClass)
        
        if blockClass in ["SQCDiagnosis", "TrendDiagnosis"]:
            log.info("   ...resetting %s, a %s..." % (blockName, blockClass))

            resetAndPropagate(block)
            
            # Collect all of the blocks upstream of this final diagnosis
            log.trace("      ...collecting blocks downstream from it ...")
            tBlocks = listBlocksGloballyDownstreamOf(diagramName, blockName)
                
            for tBlock in tBlocks:
                if tBlock not in downstreamBlocks:
                    downstreamBlocks.append(tBlock)
                    
        elif blockClass in ["SQC"]:
            log.infof("   ...resetting %s, a %s on %s...", blockName, blockClass, diagramName)
            resetAndPropagate(block)
        
        elif blockClass in ["Inhibitor"]:
            log.info("   ...resetting %s, a %s on %s..." % (blockName, blockClass, diagramName))
            sendSignal(diagramName, blockName, "inhibit", "Grade Change")

    # Now reset Final diagnosis downstream from an SQC diagnosis or a trend diagnosis and collect all of the 
    # blocks upstream of them.
    log.infof("...resetting non-constant final diagnosis that are downstream of SQC diagnosis blocks (there are %d downstream blocks)...", len(downstreamBlocks))
    upstreamBlocks=[]
    for block in downstreamBlocks:
        blockClass=stripPrefix(block.getClassName())
        blockName=block.getName()
        
        if blockClass in ["FinalDiagnosis"]:
            blockName=block.getName()
            diagramName=block.getAttributes().get("parent")
              
            # We only want to reset FDs that are not a CONSTANT type of FD.  Constant FDs are typically
            # plant status diagrams that update quickly in real time and do not make recommendations.
            # (I'm not sure how a constant FD would ever get in this list because we started from a SQC diagnosis.) 

            SQL = "Select constant from DtFinalDiagnosis FD, DtDiagram D "\
            " where D.DiagramId = FD.DiagramId "\
            " and D.DiagramName = '%s' "\
            " and FD.FinalDiagnosisName = '%s'" % (diagramName, blockName)

            constant = system.db.runScalarQuery(SQL, database)

            if constant == 0:
                log.infof("   ... resetting Final Diagnosis: %s on %s...", blockName, diagramName)
                resetAndPropagate(block)
                
                # Collect all of the blocks upstream of this final diagnosis
                log.tracef("   ... collecting blocks upstream from it ...")
                try:
                    tBlocks = listBlocksGloballyUpstreamOf(diagramName, blockName)
                except:
                    errorText = catchError("%s.resetApplication listing blocks upstream of %s" % (__name__, blockName))
                    log.error(errorText)
                    tBlocks = []
                
                for tBlock in tBlocks:
                    if tBlock not in upstreamBlocks:
                        upstreamBlocks.append(tBlock)
            else:
                log.info("   ... skipping a constant final diagnosis: %s..." % (blockName))

    log.tracef("...collected %d blocks upstream of unit %s final diagnosis...", len(upstreamBlocks), unit)

    # Remove latched blocks and blocks upstream of the latched blocks from our list of blocks. 
    log.infof("There are %d upstream blocks...", len(upstreamBlocks))
    upstreamBlocks = removeLatchedBlocks(upstreamBlocks)
    log.infof("   ...there are %d upstream blocks after removing upstream blocks...", len(upstreamBlocks))
    
    '''
    Now that we have the list of blocks upstream from all of the non-constant final diagnosis that are not upstream of a 
    latch block the million dollar question is what do we need to do to them.  The difficult thing is to sort out things that
    were required in the old platform due to some idiosyncrosy with GDA, since symbolic ai is fundamentally 
    different in how data propagates, we may not need to do the same thing when the grade changes!  We do know that we
    need to twiddle the truth pulse objects. 
    '''    
    
    log.info("...touching TruthValuePulse blocks...")
    for block in upstreamBlocks:
        blockClass=stripPrefix(block.getClassName())
        blockName=block.getName()
        
        log.trace("      looking at %s - %s" % (blockName, blockClass))

        if blockClass in ["TruthValuePulse"]:
            diagramName=block.getAttributes().get("parent")

            log.info("   ...resetting a %s named: %s on diagram: %s..." % (blockClass, blockName, diagramName))
            sendSignal(diagramName, blockName, "reset", "Grade Change")

    return

def resetAndPropagate(block):
    '''
    Reset a block, set the block state and propagate it's state.
    '''
    
    blockName=block.getName()
    blockAttributes = block.getAttributes()            
    diagramName = blockAttributes.get("parent", None)

    resetBlock(diagramName, blockName)
    setBlockState(diagramName, blockName, "UNKNOWN")
    propagateBlockState(diagramName, blockName)

def resetBlock(diagramName, blockName):
    log.infof("In %s.resetBlock() with %s on %s", __name__, blockName, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.resetBlock(projectResourceId, blockName)
    else:
        handler = ApplicationRequestHandler()
        handler.resetBlock(projectResourceId, blockName)
    log.tracef("...block has been reset!")

def removeLatchedBlocks(upstreamBlocks):
    '''
    Remove latched blocks and blocks upstream of latched blocks from the list of blocks
    '''
    
    log.infof("   ...removing blocks upstream of latches...")
    blocksUpstreamOfLatches=[]
    for block in upstreamBlocks:
        blockClass=stripPrefix(block.getClassName())
        
        if blockClass in ["LogicLatch"]:
            blockName=block.getName()
            log.infof("      Found a latch named %s...", blockName)
            diagramName = block.getAttributes().get("parent")
            blocks = listBlocksGloballyUpstreamOf(diagramName, blockName)
            log.infof("      ...there are %d blocks upstream of it...", len(blocks))
            for block in blocks:
                if block not in blocksUpstreamOfLatches:
                    log.tracef("         Removing an upstream %s named %s", blockClass, blockName)
                    blocksUpstreamOfLatches.append(block)

    log.infof("There are a total of %d blocks upstream of latches...", len(blocksUpstreamOfLatches))

    # Remove the blocks upstream latches from the list of all upstream blocks
    for block in blocksUpstreamOfLatches:
        if block in upstreamBlocks:
            upstreamBlocks.remove(block)
    
    return upstreamBlocks





def sendSignal(diagramName, blockName, command, message):
    log.infof("In %s.sendSignal() with %s", __name__, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.sendSignal(projectResourceId, blockName, command, message)
    else:
        handler = ApplicationRequestHandler()
        handler.sendSignal(projectResourceId, blockName, command, message)
    log.tracef("...signal has been sent!")
    

    
def setBlockState(diagramName, blockName, blockState):
    log.infof("In %s.setBlockState() with block: %s, diagram: %s, state: %s", __name__, blockName, diagramName, blockState)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.setBlockState(projectResourceId, blockName, blockState)
    else:
        handler = ApplicationRequestHandler()
        handler.setBlockState(projectResourceId, blockName, blockState)
        
def setBlockProperty(diagramName, blockName, propertyName, propertyValue):
    '''
    There are two APIs in the ControllerRequestHandler class: setBlockProperty and setBlockPropertyValue.
    The former, setBlockProperty(), does not take a value, so what in the heck is it setting???  If it doesn't take 
    a value argument then I don't have any idea what the intent is.  So I decided that the Python API is called 
    setBlockProperty() calls ControllerRequestHandler.setBlockPropertyValue().
    '''
    log.infof("In %s.setBlockProperty() with Diagram: %s, Block: %s, Property: %s, Value: %s", __name__, diagramName, blockName, propertyName, str(propertyValue))
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.setBlockPropertyValue(projectResourceId, blockName, propertyName, str(propertyValue))
    else:
        handler = ApplicationRequestHandler()
        handler.setBlockPropertyValue(projectResourceId, blockName, propertyName, str(propertyValue))

def setWatermark(diagramName):
    log.tracef("In %s.setWatermark() with %s", __name__, diagramName)
    projectResourceId = getProjectResourceId(diagramName)
    scope = getScope()
    if scope == GATEWAY:
        import com.ils.blt.gateway.ControllerRequestHandler as ControllerRequestHandler
        handler = ControllerRequestHandler.getInstance()
        handler.setWatermark(projectResourceId, WATERMARK_TEXT)
    else:    
        handler = ApplicationRequestHandler()
        handler.setWatermark(projectResourceId, WATERMARK_TEXT)
    log.tracef("...waterMark has been set!")
    
'''
Helper functions
'''

def getProjectResourceId(diagramName):
    log.tracef("In %s.getProjectResourceId() for %s...", __name__, diagramName)
    resourceType = ResourceType(MODULE_ID, TYPE_ID)
    projectName = system.util.getProjectName()
    projectResourceId = ProjectResourceId(projectName, resourceType, diagramName)
    return projectResourceId

def stripPrefix(className):
    return className[className.rfind(".") + 1:]