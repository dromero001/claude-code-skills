def open_leads(repository):
    return [lead for lead in repository.leads() if not lead.first_purchase]
