function Link(el)
	-- Matches any link starting with http:// or https://
	if el.target:match("^https?:") then
		el.attributes.target = "_blank"
		el.attributes.rel = "noopener noreferrer" -- Best practice for security
		return el
	end
end
