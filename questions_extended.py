"""
Extended question bank: the core quiz plus 22 statements per sub-axis.

For each sub-axis there are 11 statements pushing towards each pole, spread
over four extremity levels (see Question.extremity):

    MILD      -0.4   most people on either side would agree
    MODERATE   0.0   agreed by people leaning that way
    STRONG     0.4   agreed by people clearly on that side
    EXTREME    0.75  agreed only by the most committed

Mixing levels is what lets more questions pin a position down: a moderate
agrees with the mild and moderate statements of their side and rejects the
strong and extreme ones, so where agreement stops tells the scoring model
how far along the axis they are. The two directions use the same mix of
levels, so agreeing with everything still cancels out.

Statements are written for a European (often Portuguese) context.
"""

from __future__ import annotations

from questions import QUESTIONS, Question

MILD, MODERATE, STRONG, EXTREME = -0.4, 0.0, 0.4, 0.75


def _bank(axis: str, pro: list[tuple[float, str]], con: list[tuple[float, str]],
          secondary: dict[str, dict[str, float]] | None = None) -> list[Question]:
    """pro statements push `axis` towards +1, con statements towards -1."""
    secondary = secondary or {}
    out = []
    for sign, items in ((1.0, pro), (-1.0, con)):
        for level, text in items:
            out.append(Question(text, {axis: sign, **secondary.get(text, {})}, level))
    return out


EXTRA: list[Question] = [
    # Market regulation: + deregulated, - regulated
    *_bank("regulation", pro=[
        (MILD, "Some business regulations create unnecessary paperwork for small companies."),
        (MILD, "The rules for opening a new business should be simpler."),
        (MILD, "Regulators sometimes protect established companies more than consumers."),
        (MODERATE, "Companies should mostly be free to set their own prices and wages."),
        (MODERATE, "Strict labour laws make it harder for young people to find jobs."),
        (MODERATE, "The economy works best when the government stays out of the way."),
        (STRONG, "Minimum wage laws do more harm than good."),
        (STRONG, "Most consumer protection agencies should be scaled back."),
        (STRONG, "Employers should be free to hire and fire as they see fit."),
        (EXTREME, "Nearly all regulation of business should be abolished."),
        (EXTREME, "Workplace safety should be left to contracts between employers and workers."),
    ], con=[
        (MILD, "Food products should carry clear labels about their ingredients."),
        (MILD, "Banks need rules to prevent another financial crisis."),
        (MILD, "There should be a legal limit on working hours."),
        (MODERATE, "Big tech companies should be regulated much more strictly."),
        (MODERATE, "Workers should have representatives on company boards."),
        (MODERATE, "Rent increases should be limited by law."),
        (STRONG, "Large companies should be broken up when they dominate a market."),
        (STRONG, "The state should set maximum prices for basic goods like food and energy."),
        (STRONG, "Companies should need permission before laying off large numbers of workers."),
        (EXTREME, "The government should control the prices of most goods."),
        (EXTREME, "Every major business decision should need the approval of the workers."),
    ]),

    # Fiscal policy: + balanced budget / lower taxes, - public spending
    *_bank("fiscal", pro=[
        (MILD, "Public debt should not keep growing forever."),
        (MILD, "Every new public programme should say how it will be paid for."),
        (MILD, "The government should look for savings before raising taxes."),
        (MODERATE, "Income taxes are too high."),
        (MODERATE, "The state should reduce public debt even if it means spending less."),
        (MODERATE, "Lower taxes would do more for the economy than more public investment."),
        (STRONG, "Public spending should be cut sharply to lower taxes."),
        (STRONG, "A constitutional limit on government debt should be introduced."),
        (STRONG, "Inheritance tax should be abolished."),
        (EXTREME, "Income tax should be abolished altogether."),
        (EXTREME, "The government should never run a deficit, not even in a recession."),
    ], con=[
        (MILD, "In a recession, the government should spend more to support the economy."),
        (MILD, "Roads, railways and other infrastructure need more public investment."),
        (MILD, "Very large fortunes could be taxed a little more."),
        (MODERATE, "Higher public spending is worth higher taxes."),
        (MODERATE, "The state should borrow to invest in schools and hospitals."),
        (MODERATE, "Taxes on company profits should be raised."),
        (STRONG, "A yearly tax on large fortunes should be introduced."),
        (STRONG, "Public debt is not a problem as long as the money is invested well."),
        (STRONG, "The top income tax rate should be above 60%."),
        (EXTREME, "The state should guarantee a public job to anyone who wants one."),
        (EXTREME, "There should be a maximum income, with everything above it taxed at 100%."),
    ], secondary={
    }),

    # Welfare state: + minimal, - expanded
    *_bank("welfare", pro=[
        (MILD, "Benefits should encourage people to look for work."),
        (MILD, "Benefit fraud should be investigated more."),
        (MILD, "People should also save for their own retirement."),
        (MODERATE, "Unemployment benefits should be limited in time."),
        (MODERATE, "Welfare makes people too dependent on the state."),
        (MODERATE, "Charities and families should do more of what the welfare state does now."),
        (STRONG, "Public pensions should be replaced by private savings accounts."),
        (STRONG, "Most benefits should be minimal and only for those who prove they need them."),
        (STRONG, "Healthcare should be paid for mainly through private insurance."),
        (EXTREME, "The welfare state should be abolished."),
        (EXTREME, "Nobody has a right to be supported by other people's taxes."),
    ], con=[
        (MILD, "Nobody should go hungry in a rich country."),
        (MILD, "Pensions should rise at least as fast as prices."),
        (MILD, "Families with young children deserve some financial support from the state."),
        (MODERATE, "Child benefit should be paid to every family."),
        (MODERATE, "Unemployment benefits should be more generous."),
        (MODERATE, "Public childcare should be free."),
        (STRONG, "Every citizen should receive a basic income, with no conditions attached."),
        (STRONG, "University should be free for everyone."),
        (STRONG, "Dental care and medicines should be fully covered by the public health system."),
        (EXTREME, "Housing, food and energy should be provided free by the state."),
        (EXTREME, "Work should be optional, with the state paying everyone a full living wage."),
    ], secondary={
    }),

    # Ownership: + private, - public
    *_bank("ownership", pro=[
        (MILD, "Private companies often run services more efficiently than the state."),
        (MILD, "Small family businesses are the backbone of the economy."),
        (MILD, "The state should not own companies that compete with private ones."),
        (MODERATE, "State-owned companies such as the national airline should be privatised."),
        (MODERATE, "Private schools and hospitals are good for society."),
        (MODERATE, "Property rights are the foundation of a free society."),
        (STRONG, "Public broadcasting should be privatised."),
        (STRONG, "Water and energy networks should be in private hands."),
        (STRONG, "Public transport should be run by private companies."),
        (EXTREME, "Almost everything the state owns should be sold to private owners."),
        (EXTREME, "Roads and even policing could be provided by private companies."),
    ], con=[
        (MILD, "Some essential services should stay in public hands."),
        (MILD, "The water supply should remain publicly owned."),
        (MILD, "Public hospitals are essential."),
        (MODERATE, "Railways should be publicly owned."),
        (MODERATE, "Banks rescued with public money should stay in public hands."),
        (MODERATE, "The state should own stakes in strategic companies."),
        (STRONG, "Energy companies should be nationalised."),
        (STRONG, "Housing owned by large landlords should be turned into public housing."),
        (STRONG, "The largest companies should be owned by their workers."),
        (EXTREME, "Private ownership of large companies should be abolished."),
        (EXTREME, "All land should belong to the state."),
    ]),

    # Law & order: + law & order, - civil liberties
    *_bank("law_order", pro=[
        (MILD, "Police need enough resources to respond quickly to emergencies."),
        (MILD, "Repeat offenders should face tougher sentences."),
        (MILD, "Security cameras in train stations make people safer."),
        (MODERATE, "Sentences for violent crimes are too lenient."),
        (MODERATE, "Police should have more powers to stop and search people."),
        (MODERATE, "Young offenders should be tried as adults for serious crimes."),
        (STRONG, "Life imprisonment without parole should exist for the worst crimes."),
        (STRONG, "Terrorism suspects should be detainable without trial for a while."),
        (STRONG, "Facial recognition cameras should be used in all public spaces."),
        (EXTREME, "The death penalty should be introduced for the most serious crimes."),
        (EXTREME, "Civil liberties should be suspended when crime is high."),
    ], con=[
        (MILD, "Everyone accused of a crime deserves a fair trial."),
        (MILD, "Police officers should wear body cameras."),
        (MILD, "Prisons should help people find a job after release."),
        (MODERATE, "Too many people are in prison for minor offences."),
        (MODERATE, "Police violence should be investigated by an independent body."),
        (MODERATE, "Short prison sentences should be replaced by community service."),
        (STRONG, "Most prisons should be replaced by rehabilitation centres."),
        (STRONG, "Police should not be allowed to use facial recognition at all."),
        (STRONG, "Protests should never be banned, even when they disrupt traffic."),
        (EXTREME, "The police should be abolished and replaced by community services."),
        (EXTREME, "No one should ever be imprisoned for a non-violent crime."),
    ], secondary={
    }),

    # Expression: + censorship, - free speech
    *_bank("speech", pro=[
        (MILD, "Social media platforms should remove illegal content quickly."),
        (MILD, "Children should be protected from violent and pornographic content online."),
        (MILD, "Spreading false medical information during a pandemic should have consequences."),
        (MODERATE, "The state should be able to block websites spreading propaganda for hostile countries."),
        (MODERATE, "Newspapers should be fined for publishing false stories."),
        (MODERATE, "Online anonymity should be restricted so people take responsibility for what they say."),
        (STRONG, "The government should be able to censor news that threatens national security."),
        (STRONG, "Extremist parties should be banned."),
        (STRONG, "Insulting the head of state should be a crime."),
        (EXTREME, "All media should need a licence from the state."),
        (EXTREME, "Criticising the government during a crisis should be illegal."),
    ], con=[
        (MILD, "People should be free to criticise the government."),
        (MILD, "Satire and comedy should be protected even when they offend."),
        (MILD, "Journalists should be able to protect their sources."),
        (MODERATE, "Online platforms remove too much legitimate content."),
        (MODERATE, "Burning a flag in protest should be legal."),
        (MODERATE, "Governments should never pressure social media to remove posts."),
        (STRONG, "Even deeply offensive views about history should not be a crime."),
        (STRONG, "There should be no laws against blasphemy or insulting religions."),
        (STRONG, "Even extremist parties should be allowed to stand in elections."),
        (EXTREME, "There should be no legal limits on speech at all."),
        (EXTREME, "Defamation should not be a crime or grounds for a lawsuit."),
    ], secondary={
    }),

    # Power: + centralized, - participatory
    *_bank("democracy", pro=[
        (MILD, "Governments need to be able to act quickly in emergencies."),
        (MILD, "Too many referendums can make a country hard to govern."),
        (MILD, "Interest rates are best set by an independent central bank, not politicians."),
        (MODERATE, "The head of government should have more power to push laws through."),
        (MODERATE, "Parliament has too many small parties, which makes governments unstable."),
        (MODERATE, "Voting every four years is enough; citizens shouldn't be asked more often."),
        (STRONG, "A strong leader who doesn't have to bother with parliament would be good for the country."),
        (STRONG, "Judges have too much power to block government decisions."),
        (STRONG, "Voting should require passing a basic knowledge test."),
        (EXTREME, "The country would be better run without elections."),
        (EXTREME, "Opposition parties mostly get in the way and should have less say."),
    ], con=[
        (MILD, "Citizens should be consulted before big infrastructure projects."),
        (MILD, "Local governments should have more say over local issues."),
        (MILD, "How each member of parliament votes should be public."),
        (MODERATE, "Citizens should be able to propose laws by collecting signatures."),
        (MODERATE, "Randomly selected citizens' assemblies should advise parliament."),
        (MODERATE, "Regions should have more autonomy from the central government."),
        (STRONG, "All major laws should require approval in a referendum."),
        (STRONG, "Voters should be able to recall politicians before the end of their term."),
        (STRONG, "16-year-olds should be allowed to vote."),
        (EXTREME, "Parliament should be replaced by citizens voting directly on every law."),
        (EXTREME, "There should be no professional politicians; public offices should rotate among citizens."),
    ]),

    # Territory: + centralized, - decentralized
    *_bank("territory", pro=[
        (MILD, "National standards matter for things like schools and healthcare."),
        (MILD, "Too many layers of government waste money."),
        (MILD, "Some things, like defence, must be decided nationally."),
        (MODERATE, "Regional governments would mostly add bureaucracy."),
        (MODERATE, "Taxes should be set nationally, not by regions."),
        (MODERATE, "Municipalities have too much power over planning."),
        (STRONG, "The autonomous regions should lose some of their powers."),
        (STRONG, "Small municipalities should be merged into larger units run from the capital."),
        (STRONG, "Regional parties should not be allowed."),
        (EXTREME, "All political power should be concentrated in the national government."),
        (EXTREME, "Regional and local elections should be abolished."),
    ], con=[
        (MILD, "Local councils know their communities' needs best."),
        (MILD, "Some public services are best run locally."),
        (MILD, "Regions should have a say in national decisions that affect them."),
        (MODERATE, "The mainland should be divided into elected administrative regions."),
        (MODERATE, "Regions should be able to raise some of their own taxes."),
        (MODERATE, "Schools should be run by municipalities."),
        (STRONG, "The country should become a federation."),
        (STRONG, "Regions should be able to hold their own referendums."),
        (STRONG, "Health and education should be fully transferred to the regions."),
        (EXTREME, "Any region should be able to become independent if its people vote for it."),
        (EXTREME, "The national government should only handle defence and foreign affairs."),
    ]),

    # Gender & sexuality: + traditional roles, - equality
    *_bank("gender", pro=[
        (MILD, "Men and women often tend to have different interests."),
        (MILD, "Parents should decide when their children learn about sexuality."),
        (MILD, "Traditional family roles still have value for many people."),
        (MODERATE, "Children do best with a married mother and father."),
        (MODERATE, "Gender quotas in parliament are unfair."),
        (MODERATE, "Schools should not teach that gender can differ from biological sex."),
        (STRONG, "Same-sex marriage should not be legal."),
        (STRONG, "The man should be the head of the family."),
        (STRONG, "Gender transition should be banned for anyone under 18."),
        (EXTREME, "Homosexuality is wrong and should be discouraged by law."),
        (EXTREME, "Women should not hold the highest political offices."),
    ], con=[
        (MILD, "Women and men should be paid the same for the same work."),
        (MILD, "Fathers should get paid parental leave too."),
        (MILD, "Violence against women should be punished severely."),
        (MODERATE, "There should be quotas to get more women on company boards."),
        (MODERATE, "Transgender people should be able to change their legal gender."),
        (MODERATE, "Parental leave should be split equally between both parents."),
        (STRONG, "Gender-neutral toilets should be available in all public buildings."),
        (STRONG, "Same-sex couples should have equal access to IVF and surrogacy."),
        (STRONG, "Legal gender should be determined by self-declaration alone."),
        (EXTREME, "Legal gender should be abolished entirely."),
        (EXTREME, "The traditional family is an oppressive institution."),
    ]),

    # Religion: + religious, - secular
    *_bank("religion", pro=[
        (MILD, "Religious holidays are part of our national culture."),
        (MILD, "Churches do valuable charity work."),
        (MILD, "Religion can give people meaning and community."),
        (MODERATE, "Public schools should offer religious education."),
        (MODERATE, "The state should financially support the social work of churches."),
        (MODERATE, "Christian values should guide our laws."),
        (STRONG, "Our laws should reflect God's commandments."),
        (STRONG, "Religious leaders should have a say on moral issues like euthanasia."),
        (STRONG, "Shops should close on Sundays for religious reasons."),
        (EXTREME, "There should be an official state religion."),
        (EXTREME, "Atheists should not hold public office."),
    ], con=[
        (MILD, "People should be free to change or leave their religion."),
        (MILD, "The state should treat all religions equally."),
        (MILD, "Science, not religion, should guide health policy."),
        (MODERATE, "Churches should pay the same taxes as other organisations."),
        (MODERATE, "Religious symbols should be removed from courtrooms."),
        (MODERATE, "Religious schools should not receive public money."),
        (STRONG, "Religious education should be removed from public schools entirely."),
        (STRONG, "Special legal privileges for the Catholic Church should be ended."),
        (STRONG, "Religion should be kept entirely out of public life."),
        (EXTREME, "Religion does more harm than good and the state should discourage it."),
        (EXTREME, "Religious schools should be banned."),
    ]),

    # Personal morality: + moralist, - permissive
    *_bank("morality", pro=[
        (MILD, "There is too much gambling advertising."),
        (MILD, "Alcohol should not be sold to teenagers."),
        (MILD, "Pornography should be harder for children to access."),
        (MODERATE, "Prostitution should be illegal."),
        (MODERATE, "Society is losing its moral values."),
        (MODERATE, "Cannabis should remain illegal."),
        (STRONG, "Abortion should only be allowed if the mother's life is in danger."),
        (STRONG, "Euthanasia should be banned."),
        (STRONG, "Gambling should be banned."),
        (EXTREME, "Sex outside marriage is wrong."),
        (EXTREME, "Divorce should be much harder to get."),
    ], con=[
        (MILD, "Adults should be free to make their own lifestyle choices if they harm no one."),
        (MILD, "Drug addiction should be treated as a health problem, not a crime."),
        (MILD, "Couples should be free to live together without marrying."),
        (MODERATE, "Cannabis should be legal and regulated like alcohol."),
        (MODERATE, "Sex work should be legal and regulated."),
        (MODERATE, "Doctors should be allowed to help terminally ill people die."),
        (STRONG, "Possession of any drug for personal use should be decriminalised."),
        (STRONG, "Assisted dying should be available to anyone who suffers unbearably, not only the terminally ill."),
        (STRONG, "Abortion should be legal on request until at least 18 weeks."),
        (EXTREME, "All drugs should be legal and sold in licensed shops."),
        (EXTREME, "The state should not regulate any private arrangement between consenting adults, including polygamy."),
    ], secondary={
    }),

    # Migration: + restrictive, - open
    *_bank("migration", pro=[
        (MILD, "Immigration should be managed so public services can cope."),
        (MILD, "People who enter the country illegally should not be rewarded for it."),
        (MILD, "Immigrants should learn the national language."),
        (MODERATE, "Immigration levels are too high."),
        (MODERATE, "Rejected asylum seekers should be deported quickly."),
        (MODERATE, "Immigrants should only get benefits after several years of working here."),
        (STRONG, "Immigration should be cut by more than half."),
        (STRONG, "Asylum applications should be processed in centres outside Europe."),
        (STRONG, "The army should help guard the borders."),
        (EXTREME, "All immigration should be stopped."),
        (EXTREME, "Immigrants who arrived in recent years should be encouraged to leave."),
    ], con=[
        (MILD, "Refugees fleeing war should be given protection."),
        (MILD, "The economy needs immigrants to fill some jobs."),
        (MILD, "Immigrants should be treated with dignity."),
        (MODERATE, "Work visas for immigrants should be easier to get."),
        (MODERATE, "Undocumented immigrants who work here should be able to regularise their status."),
        (MODERATE, "Our country should take in more refugees."),
        (STRONG, "Immigrants should be able to vote in national elections after a few years."),
        (STRONG, "Migrants should never be held in detention centres."),
        (STRONG, "Free movement of people should extend beyond the EU to partner countries."),
        (EXTREME, "Borders should be open to anyone who wants to come."),
        (EXTREME, "Deportations should be abolished."),
    ]),

    # Citizenship: + monocultural, - multicultural
    *_bank("nationhood", pro=[
        (MILD, "Our national history should be taught with pride."),
        (MILD, "Newcomers should respect local customs."),
        (MILD, "National traditions are worth protecting."),
        (MODERATE, "Our national culture is under threat."),
        (MODERATE, "Citizenship should be harder to get."),
        (MODERATE, "Children of immigrants born here should not automatically become citizens."),
        (STRONG, "Being truly part of the nation means sharing its ancestry."),
        (STRONG, "Public services should only be offered in the national language."),
        (STRONG, "Dual citizenship should be abolished."),
        (EXTREME, "The country should belong to its native people only."),
        (EXTREME, "Mixing with other peoples weakens the nation."),
    ], con=[
        (MILD, "People of any background can be equally good citizens."),
        (MILD, "Different cultures enrich our cities."),
        (MILD, "Racism is still a problem that needs addressing."),
        (MODERATE, "Anyone born in the country should automatically be a citizen."),
        (MODERATE, "Schools should teach about the cultures of immigrant communities."),
        (MODERATE, "Public institutions should actively recruit people from ethnic minorities."),
        (STRONG, "The country should pay reparations for its colonial past and the slave trade."),
        (STRONG, "Statues honouring colonial figures should be removed."),
        (STRONG, "Ethnic minorities should have guaranteed seats in parliament."),
        (EXTREME, "National identity is an outdated idea we should move beyond."),
        (EXTREME, "Citizenship should be given to anyone who asks for it."),
    ]),

    # Integration: + sovereign, - supranational
    *_bank("sovereignty", pro=[
        (MILD, "National parliaments should have the final say on most laws."),
        (MILD, "International organisations are often too bureaucratic."),
        (MILD, "Each country should be able to control its own borders."),
        (MODERATE, "The EU has too much power over member states."),
        (MODERATE, "Our country should be able to ignore EU rules that harm its interests."),
        (MODERATE, "International courts should not overrule national courts."),
        (STRONG, "Our country should leave the euro."),
        (STRONG, "We should hold a referendum on leaving the EU."),
        (STRONG, "We should not accept any law made by a foreign institution."),
        (EXTREME, "Our country should leave the EU."),
        (EXTREME, "Our country should leave the United Nations."),
    ], con=[
        (MILD, "Countries must cooperate to solve problems like climate change."),
        (MILD, "Being in the EU has been good for our country."),
        (MILD, "Small countries get a better deal negotiating trade together."),
        (MODERATE, "The EU should decide more issues by majority vote."),
        (MODERATE, "The EU should be able to raise its own taxes."),
        (MODERATE, "International courts should be able to overrule national courts on human rights."),
        (STRONG, "The EU should have a common army."),
        (STRONG, "The president of the European Commission should be directly elected."),
        (STRONG, "Foreign policy should be decided at EU level, not by each country."),
        (EXTREME, "The EU should become a single federal state."),
        (EXTREME, "There should be a world government."),
    ], secondary={
    }),

    # Trade: + protectionist, - free trade
    *_bank("trade", pro=[
        (MILD, "Labels should say where products were made."),
        (MILD, "Farmers should be protected from unfair foreign competition."),
        (MILD, "It is risky to depend on a single foreign country for essential goods."),
        (MODERATE, "Tariffs should be used to protect domestic jobs."),
        (MODERATE, "Strategic companies should not be sold to foreign buyers."),
        (MODERATE, "Public contracts should favour national companies."),
        (STRONG, "Imports from low-wage countries should face high tariffs."),
        (STRONG, "Foreigners should not be allowed to buy farmland."),
        (STRONG, "New free trade agreements should be rejected."),
        (EXTREME, "The country should aim to produce everything it needs itself."),
        (EXTREME, "Most imports should be banned."),
    ], con=[
        (MILD, "Trade with other countries generally makes us richer."),
        (MILD, "Cheaper imports help families on low incomes."),
        (MILD, "Exporting companies are important for the economy."),
        (MODERATE, "Tariffs mostly hurt consumers."),
        (MODERATE, "Foreign investment should be welcomed."),
        (MODERATE, "The EU should sign more free trade agreements."),
        (STRONG, "Farm subsidies should be phased out."),
        (STRONG, "All tariffs should be removed."),
        (STRONG, "Foreign companies should be free to buy any company here."),
        (EXTREME, "There should be completely free trade with every country, with no exceptions."),
        (EXTREME, "Governments should never restrict trade, not even for national security."),
    ]),

    # Military: + militarist, - pacifist
    *_bank("defence", pro=[
        (MILD, "Our country needs armed forces to defend itself."),
        (MILD, "We should help allies who are attacked."),
        (MILD, "Veterans deserve support from the state."),
        (MODERATE, "Defence spending should reach at least 2% of GDP."),
        (MODERATE, "Our country should send weapons to allies at war."),
        (MODERATE, "A strong military makes peace more likely."),
        (STRONG, "Defence spending should rise to 3% of GDP or more."),
        (STRONG, "Our country should build up its own arms industry."),
        (STRONG, "Military service should be compulsory for young people."),
        (EXTREME, "Our country should be ready to use military force to defend its interests abroad."),
        (EXTREME, "Europe should build more nuclear weapons."),
    ], con=[
        (MILD, "Diplomacy should always be tried before force."),
        (MILD, "Selling weapons to dictatorships should be banned."),
        (MILD, "Military spending should be transparent."),
        (MODERATE, "Military spending should be cut to fund social programmes."),
        (MODERATE, "Our country should not send weapons to war zones."),
        (MODERATE, "Military alliances make wars more likely."),
        (STRONG, "Our country should leave NATO."),
        (STRONG, "Nuclear weapons should be banned worldwide, starting with Europe."),
        (STRONG, "Conscientious objectors should never be punished."),
        (EXTREME, "The armed forces should be abolished."),
        (EXTREME, "War is never justified, not even in self-defence."),
    ], secondary={
    }),

    # Climate: + fossil-friendly, - climate action
    *_bank("climate", pro=[
        (MILD, "Climate policies should not make energy unaffordable for poor families."),
        (MILD, "People should not be forced to give up their cars."),
        (MILD, "Our climate targets should take into account what other countries do."),
        (MODERATE, "Climate policies are hurting the economy."),
        (MODERATE, "The EU ban on new petrol cars should be scrapped."),
        (MODERATE, "Fuel taxes should be lowered."),
        (STRONG, "The country should keep using natural gas for decades."),
        (STRONG, "Climate change is exaggerated."),
        (STRONG, "Carbon taxes should be abolished."),
        (EXTREME, "Climate change is not caused by humans."),
        (EXTREME, "All climate targets should be abandoned."),
    ], con=[
        (MILD, "Climate change is a real problem."),
        (MILD, "Public transport should be improved to reduce car use."),
        (MILD, "Buildings should be better insulated to save energy."),
        (MODERATE, "Flights should be taxed more to reduce emissions."),
        (MODERATE, "Gas power plants should be phased out quickly."),
        (MODERATE, "Cities should limit car traffic in their centres."),
        (STRONG, "Short flights should be banned where a train alternative exists."),
        (STRONG, "The country should reach net-zero emissions before 2040."),
        (STRONG, "All new oil and gas exploration should be banned."),
        (EXTREME, "Private cars should be phased out entirely."),
        (EXTREME, "We should accept a lower standard of living to stop climate change."),
    ]),

    # Nature: + development, - conservation
    *_bank("conservation", pro=[
        (MILD, "We need to build more housing, even on some green land."),
        (MILD, "Farmers know best how to look after the countryside."),
        (MILD, "Environmental rules for small building projects should be simpler."),
        (MODERATE, "Too much land is protected from development."),
        (MODERATE, "Mining for lithium should be allowed in protected areas if it brings jobs."),
        (MODERATE, "Wolves should be culled when they harm livestock."),
        (STRONG, "Economic development should come before protecting wildlife."),
        (STRONG, "Environmental impact assessments should be abolished."),
        (STRONG, "Hunting rules should be relaxed."),
        (EXTREME, "Nature is there for humans to use as we see fit."),
        (EXTREME, "Protected natural areas should be opened to construction."),
    ], con=[
        (MILD, "Forests should be protected from illegal logging."),
        (MILD, "Rivers and beaches should be kept clean."),
        (MILD, "Cities need more parks and trees."),
        (MODERATE, "Intensive farming should be reduced to protect nature."),
        (MODERATE, "Pesticides that harm bees should be banned."),
        (MODERATE, "At least 30% of the land should be protected for nature."),
        (STRONG, "Bullfighting should be banned."),
        (STRONG, "Large areas of farmland should be returned to the wild."),
        (STRONG, "The state should discourage eating meat."),
        (EXTREME, "Animals should have the same basic rights as humans."),
        (EXTREME, "Humans should leave half of the planet to nature."),
    ]),
]

EXTRA += [
    # AI & automation: + embrace, - restrict
    *_bank("ai", pro=[
        (MILD, "AI tools can make public services faster."),
        (MILD, "Students should learn to use AI at school."),
        (MILD, "AI can help doctors diagnose diseases."),
        (MODERATE, "AI will create more jobs than it destroys."),
        (MODERATE, "Self-driving cars should be allowed on public roads."),
        (MODERATE, "The government should invest heavily in AI research."),
        (STRONG, "AI should be allowed to decide on benefits and loans."),
        (STRONG, "Companies should be free to replace workers with automation."),
        (STRONG, "AI rules should be loosened so Europe can compete with the US and China."),
        (EXTREME, "We should develop superintelligent AI as fast as possible."),
        (EXTREME, "AI systems should eventually run most of government."),
    ], con=[
        (MILD, "People should be told when they are talking to an AI."),
        (MILD, "AI-generated images should be clearly labelled."),
        (MILD, "Companies should be responsible for harm caused by their AI."),
        (MODERATE, "AI should never be used to decide who gets a job."),
        (MODERATE, "Automation should be taxed to protect workers."),
        (MODERATE, "Deepfake technology should be strictly limited."),
        (STRONG, "Facial recognition AI should be banned."),
        (STRONG, "Companies should need a licence to build powerful AI models."),
        (STRONG, "AI in schools does more harm than good."),
        (EXTREME, "Development of advanced AI should be stopped worldwide."),
        (EXTREME, "Robots and AI should not be allowed to replace human jobs at all."),
    ], secondary={
    }),

    # Biotech & genetics: + embrace, - restrict
    *_bank("biotech", pro=[
        (MILD, "Vaccines made with new genetic technologies should be used."),
        (MILD, "Gene therapies for rare diseases should be available."),
        (MILD, "Scientists should be free to research how genes work."),
        (MODERATE, "Gene-edited crops should be treated like normal crops if they are safe."),
        (MODERATE, "Embryos may be screened for serious genetic diseases."),
        (MODERATE, "Lab-grown meat should be allowed on the market."),
        (STRONG, "Editing the genes of embryos to prevent disease should be allowed."),
        (STRONG, "Cloning human cells for medical research should be allowed."),
        (STRONG, "Restrictions on genetically modified food should be lifted."),
        (EXTREME, "Parents should be allowed to choose genetic traits for their children."),
        (EXTREME, "Humans should use technology to enhance their bodies and minds beyond natural limits."),
    ], con=[
        (MILD, "Genetically modified food should be clearly labelled."),
        (MILD, "Genetic research needs strong ethical oversight."),
        (MILD, "Our genetic data should stay private."),
        (MODERATE, "Genetically modified crops should not be grown in our country."),
        (MODERATE, "Lab-grown meat should be banned."),
        (MODERATE, "Scientists are going too far with genetic engineering."),
        (STRONG, "All genetic modification of animals should be banned."),
        (STRONG, "Screening embryos for anything other than serious disease should be banned."),
        (STRONG, "Gene-edited food should be banned."),
        (EXTREME, "All genetic engineering should be banned."),
        (EXTREME, "Humans should never interfere with nature's genetic design."),
    ]),

    # Innovation policy: + permissionless, - precautionary
    *_bank("innovation", pro=[
        (MILD, "Innovation is important for future prosperity."),
        (MILD, "Start-ups should face less red tape."),
        (MILD, "Public funding for science should be increased."),
        (MODERATE, "Regulators often slow down useful new technologies."),
        (MODERATE, "Delivery drones should be allowed in cities."),
        (MODERATE, "The EU regulates technology too much."),
        (STRONG, "Experimental medicines should be available to anyone willing to take the risk."),
        (STRONG, "New small nuclear reactors should be built quickly."),
        (STRONG, "Companies should be free to try out new technologies without prior approval."),
        (EXTREME, "Technological progress should never be slowed by regulation."),
        (EXTREME, "Humanity should aim to settle other planets, whatever the cost."),
    ], con=[
        (MILD, "New products should be safety-tested before going on sale."),
        (MILD, "Technology companies should not be above the law."),
        (MILD, "We should think about the social effects of new technology."),
        (MODERATE, "New technologies should be banned until proven safe."),
        (MODERATE, "Children should not have smartphones before age 14."),
        (MODERATE, "Social media is doing more harm than good."),
        (STRONG, "Social media should be banned for under-16s."),
        (STRONG, "Cryptocurrencies should be banned."),
        (STRONG, "Technological progress is making people less happy."),
        (EXTREME, "We should return to a simpler life with much less technology."),
        (EXTREME, "Smartphones should be banned."),
    ]),
]

EXTENDED_QUESTIONS: list[Question] = QUESTIONS + EXTRA


def _check_bank() -> None:
    texts = [q.text for q in EXTENDED_QUESTIONS]
    assert len(texts) == len(set(texts)), "duplicate statements"
    # Secondary weights (a statement's effect on sliders other than its main
    # one) must be balanced too: equal total weight towards each pole, or
    # random answers drift (scripts/check_compass_bias.py).
    for questions in (QUESTIONS, EXTENDED_QUESTIONS):
        secondary: dict[str, float] = {}
        for q in questions:
            for key, w in q.weights.items():
                if key != q.main_axis:
                    secondary[key] = secondary.get(key, 0.0) + w
        assert all(abs(v) < 1e-9 for v in secondary.values()), f"unbalanced secondary weights: {secondary}"
    per_axis: dict[str, list[float]] = {}
    for q in EXTRA:
        per_axis.setdefault(q.main_axis, []).append(q.weights[q.main_axis] * (1 + q.extremity))
    for axis, values in per_axis.items():
        pos = sorted(v for v in values if v > 0)
        neg = sorted(-v for v in values if v < 0)
        assert pos == neg, f"{axis}: the two directions must use the same mix of extremity levels"


_check_bank()
